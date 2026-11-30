"""Lógica de validación, formato y cálculo proporcional de propinas."""

from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re

from calculated_tip.models import (
    DATETIME_FORMAT,
    DEFAULT_PERIOD_KEY,
    PERIOD_OPTIONS,
    RESPONSABLES,
    EmployeeGroupInput,
    GroupTipResult,
    HourAdjustmentInput,
    PeriodOption,
    SavedTipRecord,
    TipCalculationResult,
)


class ValidationError(ValueError):
    """Error de validación en los datos ingresados por el usuario."""


def get_period_option(period_key: str) -> PeriodOption:
    """Obtiene la configuración del periodo indicado o lanza ValidationError."""
    if period_key not in PERIOD_OPTIONS:
        raise ValidationError(f"Periodo de reparto no válido: {period_key}")
    return PERIOD_OPTIONS[period_key]


def default_period_hours(weekly_hours: int, period_key: str = DEFAULT_PERIOD_KEY) -> Decimal:
    """Calcula las horas estándar del periodo para una jornada semanal."""
    period = get_period_option(period_key)
    return Decimal(weekly_hours) * period.weeks_multiplier


def parse_decimal_input(raw_value: str, field_name: str, allow_zero: bool = False) -> Decimal:
    """Convierte texto numérico con coma o punto decimal a Decimal validado."""
    cleaned = raw_value.strip().replace("€", "").replace(" ", "")
    if not cleaned:
        raise ValidationError(f"El campo '{field_name}' es obligatorio.")

    # Soporta formatos europeos (1.200,50) y anglosajones (1,200.50)
    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")

    try:
        value = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValidationError(f"El valor de '{field_name}' no es un número válido.") from exc

    if not value.is_finite():
        raise ValidationError(f"El valor de '{field_name}' no es válido.")

    if allow_zero:
        if value < Decimal("0"):
            raise ValidationError(f"El campo '{field_name}' no puede ser negativo.")
    elif value <= Decimal("0"):
        raise ValidationError(f"El campo '{field_name}' debe ser mayor que 0.")

    return value


def parse_people_count(raw_value: str, field_name: str) -> int:
    """Convierte la cantidad de personas (vacío = 0) a entero no negativo."""
    cleaned = raw_value.strip()
    if not cleaned:
        return 0

    try:
        count = int(cleaned)
    except ValueError as exc:
        raise ValidationError(f"La cantidad en '{field_name}' debe ser un número entero.") from exc

    if count < 0:
        raise ValidationError(f"La cantidad en '{field_name}' no puede ser negativa.")
    return count


def format_decimal_es(value: Decimal, decimals: int = 2, trim_trailing_zeros: bool = False) -> str:
    """Formatea un Decimal usando coma decimal al estilo español."""
    quant = Decimal("1") if decimals == 0 else Decimal(f"1e-{decimals}")
    rounded = value.quantize(quant, rounding=ROUND_HALF_UP)
    text = f"{rounded:.{decimals}f}"
    if trim_trailing_zeros and "." in text:
        text = text.rstrip("0").rstrip(".")
    return text.replace(".", ",")


def format_eur(amount: Decimal, trim_zero_cents: bool = False) -> str:
    """Formatea un importe en euros."""
    if trim_zero_cents:
        rounded = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if rounded == rounded.to_integral_value():
            return f"{int(rounded)} €"
    return f"{format_decimal_es(amount, decimals=2)} €"


def format_hours(hours: Decimal) -> str:
    """Formatea horas evitando ceros decimales innecesarios."""
    return f"{format_decimal_es(hours, decimals=2, trim_trailing_zeros=True)} h"


def format_hourly_rate(rate: Decimal) -> str:
    """Formatea el valor por hora trabajada mostrando 2 a 4 decimales según precisión."""
    rounded_4 = rate.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    rounded_2 = rate.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if rounded_4 == rounded_2:
        return f"{format_decimal_es(rounded_2, decimals=2)} €/h"
    return f"{format_decimal_es(rounded_4, decimals=4, trim_trailing_zeros=True)} €/h"


def build_summary_text(breakdown: tuple[GroupTipResult, ...]) -> str:
    """Genera el resumen compacto por jornada (p. ej. '40H: 60 €, 30H: 45 €, 20H: 30 €')."""
    parts: list[str] = []
    for item in breakdown:
        tip_text = format_eur(item.tip_per_person, trim_zero_cents=True)
        if item.is_custom:
            hours_text = format_hours(item.hours_per_person)
            parts.append(f"{item.label} ({hours_text}, {item.people_count} pers.): {tip_text}")
        else:
            parts.append(f"{item.label} ({item.people_count} pers.): {tip_text}")
    return ", ".join(parts)


def resolve_effective_groups(
    tier_groups: list[EmployeeGroupInput] | tuple[EmployeeGroupInput, ...],
    adjustments: list[HourAdjustmentInput] | tuple[HourAdjustmentInput, ...] = (),
) -> list[EmployeeGroupInput]:
    """Aplica reducciones por bajas/ausencias y sumas extra sobre los grupos de jornada."""
    remaining_people: dict[str, int] = {group.label: group.people_count for group in tier_groups}
    tier_base_hours: dict[str, Decimal] = {group.label: group.hours_per_person for group in tier_groups}
    reductions_by_tier: dict[str, list[EmployeeGroupInput]] = {group.label: [] for group in tier_groups}
    extra_groups: list[EmployeeGroupInput] = []

    for adj in adjustments:
        if adj.people_count <= 0:
            raise ValidationError("La cantidad de personas en el ajuste debe ser al menos 1.")
        if adj.hours <= Decimal("0"):
            raise ValidationError("Las horas del ajuste deben ser mayores que 0.")

        note_clean = adj.label.strip()
        if adj.mode == "reducir":
            tier = (adj.target_tier or "").strip()
            if tier not in remaining_people:
                raise ValidationError(f"Jornada objetivo no válida para reducir: '{tier}'.")
            if remaining_people[tier] == 0:
                raise ValidationError(
                    f"No hay personas disponibles en {tier} para aplicar la reducción."
                )
            if adj.people_count > remaining_people[tier]:
                raise ValidationError(
                    f"No puedes reducir {adj.people_count} persona(s) en {tier}: "
                    f"solo quedan {remaining_people[tier]} disponible(s)."
                )

            base_hours = tier_base_hours[tier]
            if adj.hours > base_hours:
                raise ValidationError(
                    f"No puedes descontar {format_hours(adj.hours)} en {tier} "
                    f"porque su jornada es de {format_hours(base_hours)}."
                )

            remaining_people[tier] -= adj.people_count
            effective_hours = base_hours - adj.hours
            note_suffix = f" · {note_clean}" if note_clean else ""
            adj_label = f"{tier} (-{format_hours(adj.hours)}{note_suffix})"
            reductions_by_tier[tier].append(
                EmployeeGroupInput(
                    label=adj_label,
                    people_count=adj.people_count,
                    hours_per_person=effective_hours,
                    weekly_hours=None,
                    is_custom=True,
                )
            )
        elif adj.mode == "sumar":
            extra_groups.append(
                EmployeeGroupInput(
                    label=note_clean or "Horas extra",
                    people_count=adj.people_count,
                    hours_per_person=adj.hours,
                    weekly_hours=None,
                    is_custom=True,
                )
            )
        else:
            raise ValidationError(f"Tipo de ajuste no válido: '{adj.mode}'.")

    effective: list[EmployeeGroupInput] = []
    for group in tier_groups:
        rem = remaining_people[group.label]
        if rem > 0:
            effective.append(
                EmployeeGroupInput(
                    label=group.label,
                    people_count=rem,
                    hours_per_person=group.hours_per_person,
                    weekly_hours=group.weekly_hours,
                    is_custom=group.is_custom,
                )
            )
        effective.extend(reductions_by_tier[group.label])

    effective.extend(extra_groups)
    return effective


def calculate_tips(
    total_tip: Decimal,
    groups: list[EmployeeGroupInput] | tuple[EmployeeGroupInput, ...],
    responsable: str,
    period_key: str = DEFAULT_PERIOD_KEY,
    calculated_at: datetime | None = None,
) -> TipCalculationResult:
    """Calcula el reparto proporcional de propinas según horas trabajadas."""
    responsable_clean = responsable.strip()
    if responsable_clean not in RESPONSABLES:
        raise ValidationError(
            "Debes seleccionar un responsable válido (Yesti, Juanma o Marianela)."
        )

    if total_tip <= Decimal("0"):
        raise ValidationError("El total de propina debe ser mayor que 0 €.")

    period = get_period_option(period_key)

    active_groups: list[EmployeeGroupInput] = []
    for group in groups:
        if group.people_count < 0:
            raise ValidationError(f"La cantidad de personas en '{group.label}' no puede ser negativa.")
        if group.people_count == 0:
            continue
        if group.is_custom:
            if group.hours_per_person < Decimal("0"):
                raise ValidationError(
                    f"Las horas trabajadas para '{group.label}' no pueden ser negativas."
                )
        elif group.hours_per_person <= Decimal("0"):
            raise ValidationError(
                f"Las horas trabajadas para '{group.label}' deben ser mayores que 0."
            )
        active_groups.append(group)

    if not active_groups:
        raise ValidationError("Debes ingresar al menos una persona en alguna jornada.")

    total_people = sum(group.people_count for group in active_groups)
    total_hours = sum(
        (Decimal(group.people_count) * group.hours_per_person for group in active_groups),
        start=Decimal("0"),
    )

    if total_hours <= Decimal("0"):
        raise ValidationError("El total de horas del equipo debe ser mayor que 0.")

    hourly_rate = total_tip / total_hours

    breakdown_list: list[GroupTipResult] = []
    total_distributed = Decimal("0.00")

    for group in active_groups:
        exact_per_person = (total_tip * group.hours_per_person) / total_hours
        tip_per_person = exact_per_person.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        group_total_tip = (tip_per_person * Decimal(group.people_count)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        group_total_hours = Decimal(group.people_count) * group.hours_per_person

        breakdown_list.append(
            GroupTipResult(
                label=group.label,
                people_count=group.people_count,
                hours_per_person=group.hours_per_person,
                total_hours=group_total_hours,
                tip_per_person=tip_per_person,
                group_total_tip=group_total_tip,
                weekly_hours=group.weekly_hours,
                is_custom=group.is_custom,
            )
        )
        total_distributed += group_total_tip

    breakdown = tuple(breakdown_list)
    rounding_difference = (total_tip.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) - total_distributed).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    timestamp = calculated_at or datetime.now()
    summary_text = build_summary_text(breakdown)

    return TipCalculationResult(
        responsable=responsable_clean,
        total_tip=total_tip.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        period_key=period.key,
        period_label=period.label,
        total_people=total_people,
        total_hours=total_hours,
        hourly_rate=hourly_rate,
        total_distributed=total_distributed,
        rounding_difference=rounding_difference,
        breakdown=breakdown,
        calculated_at=timestamp,
        summary_text=summary_text,
    )


def result_to_saved_record(result: TipCalculationResult) -> SavedTipRecord:
    """Convierte un TipCalculationResult en el registro resumido para persistencia."""
    breakdown_rows = tuple(
        {
            "label": item.label,
            "people_count": item.people_count,
            "hours_per_person": format_hours(item.hours_per_person),
            "tip_per_person": format_eur(item.tip_per_person),
            "group_total_tip": format_eur(item.group_total_tip),
        }
        for item in result.breakdown
    )
    return SavedTipRecord(
        responsable=result.responsable,
        total_tip=f"{result.total_tip:.2f}",
        formatted_total=format_eur(result.total_tip),
        fecha=result.calculated_at.strftime(DATETIME_FORMAT),
        resumen=result.summary_text,
        period_label=result.period_label,
        total_hours=format_hours(result.total_hours),
        hourly_rate=format_hourly_rate(result.hourly_rate),
        breakdown=breakdown_rows,
    )


def parse_saved_breakdown_rows(record: SavedTipRecord) -> list[tuple[str, str, str, str, str]]:
    """Devuelve filas tabulares (jornada, personas, horas, propina_cu, subtotal) del registro."""
    if record.breakdown:
        rows: list[tuple[str, str, str, str, str]] = []
        for entry in record.breakdown:
            rows.append(
                (
                    str(entry.get("label", "—")),
                    str(entry.get("people_count", "—")),
                    str(entry.get("hours_per_person", "—")),
                    str(entry.get("tip_per_person", "—")),
                    str(entry.get("group_total_tip", "—")),
                )
            )
        return rows

    # Compatibilidad con registros anteriores guardados solo como texto resumen
    parsed: list[tuple[str, str, str, str, str]] = []
    for raw_label, raw_tip in re.findall(r"([^:]+?):\s*([0-9.,]+\s*€)", record.resumen):
        left = raw_label.strip().lstrip(",").strip()
        label = left
        people = "—"
        hours = "—"
        if "(" in left and left.endswith(")"):
            label_part, meta_part = left.split("(", 1)
            label = label_part.strip()
            meta_clean = meta_part[:-1]
            people_match = re.search(r"(\d+)\s*pers\.", meta_clean)
            if people_match:
                people = people_match.group(1)
            hours_match = re.search(r"([0-9.,]+\s*h)\b", meta_clean)
            if hours_match:
                hours = hours_match.group(1)
        parsed.append((label, people, hours, raw_tip.strip(), "—"))
    return parsed
