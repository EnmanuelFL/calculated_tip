"""Modelos de datos y constantes para la calculadora de propinas."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

RESPONSABLES: tuple[str, ...] = ("Yesti", "Juanma", "Marianela")
STANDARD_WEEKLY_TIERS: tuple[int, ...] = (40, 30, 20, 10)
DEFAULT_PERIOD_KEY = "quincenal"
DATETIME_FORMAT = "%d/%m/%Y %H:%M"
TIP_INPUT_PLACEHOLDER = "Ingresa el total de propina"


@dataclass(frozen=True)
class PeriodOption:
    """Configuración de un periodo de reparto."""

    key: str
    label: str
    weeks_multiplier: Decimal
    days_label: str


PERIOD_OPTIONS: dict[str, PeriodOption] = {
    "quincenal": PeriodOption(
        key="quincenal",
        label="Quincenal (15 días / 2 sem.)",
        weeks_multiplier=Decimal("2"),
        days_label="quincena",
    ),
    "semanal": PeriodOption(
        key="semanal",
        label="Semanal (7 días / 1 sem.)",
        weeks_multiplier=Decimal("1"),
        days_label="semana",
    ),
    "mensual": PeriodOption(
        key="mensual",
        label="Mensual (30 días / 4 sem.)",
        weeks_multiplier=Decimal("4"),
        days_label="mes",
    ),
}


@dataclass(frozen=True)
class EmployeeGroupInput:
    """Entrada de un grupo de empleados para el cálculo de propinas."""

    label: str
    people_count: int
    hours_per_person: Decimal
    weekly_hours: int | None = None
    is_custom: bool = False


@dataclass(frozen=True)
class HourAdjustmentInput:
    """Ajuste individual sobre jornadas estándar: reducción por baja/ausencia o suma extra."""

    mode: str  # "reducir" | "sumar"
    people_count: int
    hours: Decimal
    label: str = ""
    target_tier: str | None = None


@dataclass(frozen=True)
class GroupTipResult:
    """Resultado calculado para un grupo o ajuste individual."""

    label: str
    people_count: int
    hours_per_person: Decimal
    total_hours: Decimal
    tip_per_person: Decimal
    group_total_tip: Decimal
    weekly_hours: int | None = None
    is_custom: bool = False


@dataclass(frozen=True)
class TipCalculationResult:
    """Resultado completo de un reparto de propinas."""

    responsable: str
    total_tip: Decimal
    period_key: str
    period_label: str
    total_people: int
    total_hours: Decimal
    hourly_rate: Decimal
    total_distributed: Decimal
    rounding_difference: Decimal
    breakdown: tuple[GroupTipResult, ...]
    calculated_at: datetime = field(default_factory=datetime.now)
    summary_text: str = ""


@dataclass(frozen=True)
class SavedTipRecord:
    """Registro persistido del último cálculo guardado."""

    responsable: str
    total_tip: str
    formatted_total: str
    fecha: str
    resumen: str
    period_label: str = "Quincenal (15 días / 2 sem.)"
    total_hours: str = ""
    hourly_rate: str = ""
    breakdown: tuple[dict[str, str | int], ...] = ()
