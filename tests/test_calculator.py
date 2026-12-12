"""Pruebas unitarias para la lógica de cálculo de propinas."""

from datetime import datetime
from decimal import Decimal
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from calculated_tip.calculator import (  # noqa: E402
    ValidationError,
    calculate_tips,
    default_period_hours,
    format_eur,
    format_hourly_rate,
    parse_decimal_input,
    parse_people_count,
    parse_saved_breakdown_rows,
    resolve_effective_groups,
    result_to_saved_record,
)
from calculated_tip.models import EmployeeGroupInput, HourAdjustmentInput, SavedTipRecord  # noqa: E402


class TestTipCalculator(unittest.TestCase):
    def test_spec_validation_example_600_eur(self) -> None:
        groups = [
            EmployeeGroupInput("40H", people_count=7, hours_per_person=Decimal("80"), weekly_hours=40),
            EmployeeGroupInput("30H", people_count=2, hours_per_person=Decimal("60"), weekly_hours=30),
            EmployeeGroupInput("20H", people_count=3, hours_per_person=Decimal("40"), weekly_hours=20),
            EmployeeGroupInput("10H", people_count=0, hours_per_person=Decimal("20"), weekly_hours=10),
        ]
        dt = datetime(2026, 11, 30, 16, 30)
        result = calculate_tips(
            total_tip=Decimal("600"),
            groups=groups,
            responsable="Juanma",
            period_key="quincenal",
            calculated_at=dt,
        )

        self.assertEqual(result.total_hours, Decimal("800"))
        self.assertEqual(result.total_people, 12)
        self.assertEqual(result.hourly_rate, Decimal("0.75"))
        self.assertEqual(format_hourly_rate(result.hourly_rate), "0,75 €/h")
        self.assertEqual(result.total_distributed, Decimal("600.00"))
        self.assertEqual(result.rounding_difference, Decimal("0.00"))

        # El grupo de 10H (0 personas) no debe aparecer en el desglose
        self.assertEqual([item.label for item in result.breakdown], ["40H", "30H", "20H"])

        by_label = {item.label: item for item in result.breakdown}
        self.assertEqual(by_label["40H"].tip_per_person, Decimal("60.00"))
        self.assertEqual(by_label["30H"].tip_per_person, Decimal("45.00"))
        self.assertEqual(by_label["20H"].tip_per_person, Decimal("30.00"))

        saved = result_to_saved_record(result)
        self.assertEqual(saved.responsable, "Juanma")
        self.assertEqual(saved.formatted_total, "600,00 €")
        self.assertEqual(saved.fecha, "30/11/2026 16:30")
        self.assertIn("40H (7 pers.): 60 €", saved.resumen)
        self.assertIn("30H (2 pers.): 45 €", saved.resumen)
        self.assertIn("20H (3 pers.): 30 €", saved.resumen)

    def test_custom_real_hours_adjustment(self) -> None:
        groups = [
            EmployeeGroupInput("40H", people_count=1, hours_per_person=Decimal("80"), weekly_hours=40),
            EmployeeGroupInput(
                "Baja parcial",
                people_count=1,
                hours_per_person=Decimal("40"),
                is_custom=True,
            ),
        ]
        result = calculate_tips(
            total_tip=Decimal("120"),
            groups=groups,
            responsable="Marianela",
        )
        self.assertEqual(result.total_hours, Decimal("120"))
        self.assertEqual(result.hourly_rate, Decimal("1"))
        self.assertEqual(result.breakdown[0].tip_per_person, Decimal("80.00"))
        self.assertEqual(result.breakdown[1].tip_per_person, Decimal("40.00"))

    def test_requires_valid_responsable(self) -> None:
        groups = [EmployeeGroupInput("40H", people_count=2, hours_per_person=Decimal("80"), weekly_hours=40)]
        with self.assertRaises(ValidationError):
            calculate_tips(Decimal("100"), groups, responsable="")
        with self.assertRaises(ValidationError):
            calculate_tips(Decimal("100"), groups, responsable="Pedro")

    def test_requires_at_least_one_person(self) -> None:
        groups = [EmployeeGroupInput("10H", people_count=0, hours_per_person=Decimal("20"), weekly_hours=10)]
        with self.assertRaises(ValidationError):
            calculate_tips(Decimal("100"), groups, responsable="Juanma")

    def test_parse_decimal_formats(self) -> None:
        self.assertEqual(parse_decimal_input("600", "Total"), Decimal("600"))
        self.assertEqual(parse_decimal_input("600,50", "Total"), Decimal("600.50"))
        self.assertEqual(parse_decimal_input(" 600.75 € ", "Total"), Decimal("600.75"))
        self.assertEqual(parse_decimal_input("1.200,50", "Total"), Decimal("1200.50"))
        self.assertEqual(parse_decimal_input("1,200.50", "Total"), Decimal("1200.50"))

        for invalid in ("", "0", "-10", "abc", "Ingresa el total de propina"):
            with self.assertRaises(ValidationError):
                parse_decimal_input(invalid, "Total")

    def test_parse_people_count(self) -> None:
        self.assertEqual(parse_people_count("", "40H"), 0)
        self.assertEqual(parse_people_count(" 0 ", "40H"), 0)
        self.assertEqual(parse_people_count("7", "40H"), 7)
        with self.assertRaises(ValidationError):
            parse_people_count("-1", "40H")
        with self.assertRaises(ValidationError):
            parse_people_count("2.5", "40H")

    def test_period_hours_and_formatting(self) -> None:
        self.assertEqual(default_period_hours(40, "quincenal"), Decimal("80"))
        self.assertEqual(default_period_hours(30, "semanal"), Decimal("30"))
        self.assertEqual(default_period_hours(20, "mensual"), Decimal("80"))
        self.assertEqual(format_eur(Decimal("30.00"), trim_zero_cents=True), "30 €")
        self.assertEqual(format_eur(Decimal("30.50"), trim_zero_cents=True), "30,50 €")
        self.assertEqual(format_hourly_rate(Decimal("1.136363")), "1,14 €/h")
        self.assertEqual(format_hourly_rate(Decimal("0.75")), "0,75 €/h")

    def test_parse_saved_breakdown_rows_structured_and_legacy(self) -> None:
        legacy = SavedTipRecord(
            responsable="Juanma",
            total_tip="100.00",
            formatted_total="100,00 €",
            fecha="30/11/2026 16:30",
            resumen="40H (2 pers.): 35 €, Baja parcial (64,5 h, 1 pers.): 30 €",
        )
        rows = parse_saved_breakdown_rows(legacy)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0], ("40H", "2", "—", "35 €", "—"))
        self.assertEqual(rows[1], ("Baja parcial", "1", "64,5 h", "30 €", "—"))

    def test_resolve_effective_groups_with_reduction_and_extra(self) -> None:
        base = [
            EmployeeGroupInput("40H", people_count=7, hours_per_person=Decimal("80"), weekly_hours=40),
            EmployeeGroupInput("30H", people_count=2, hours_per_person=Decimal("60"), weekly_hours=30),
        ]
        adjustments = [
            HourAdjustmentInput(
                mode="reducir",
                target_tier="40H",
                people_count=1,
                hours=Decimal("16"),
                label="Baja médica",
            ),
            HourAdjustmentInput(
                mode="sumar",
                people_count=1,
                hours=Decimal("16"),
                label="Refuerzo finde",
            ),
        ]
        resolved = resolve_effective_groups(base, adjustments)
        result = calculate_tips(Decimal("680"), resolved, responsable="Juanma")
        self.assertEqual(result.total_hours, Decimal("680"))
        self.assertEqual(result.total_people, 8 + 2)  # 6 (40H) + 1 (baja) + 2 (30H) + 1 (extra)
        by_label = {item.label: item for item in result.breakdown}
        self.assertEqual(by_label["40H"].people_count, 6)
        self.assertEqual(by_label["40H (-16 h · Baja médica)"].tip_per_person, Decimal("64.00"))
        self.assertEqual(by_label["Refuerzo finde"].tip_per_person, Decimal("16.00"))

    def test_resolve_effective_groups_full_leave_and_invalid_reduction(self) -> None:
        base = [
            EmployeeGroupInput("40H", people_count=2, hours_per_person=Decimal("80"), weekly_hours=40),
        ]
        # Baja completa de 80 h -> 0 € para esa persona, 100 % para la otra
        resolved = resolve_effective_groups(
            base,
            [HourAdjustmentInput(mode="reducir", target_tier="40H", people_count=1, hours=Decimal("80"), label="Baja")],
        )
        result = calculate_tips(Decimal("100"), resolved, responsable="Juanma")
        self.assertEqual(result.breakdown[0].tip_per_person, Decimal("100.00"))
        self.assertEqual(result.breakdown[1].tip_per_person, Decimal("0.00"))

        with self.assertRaises(ValidationError):
            resolve_effective_groups(
                base,
                [HourAdjustmentInput(mode="reducir", target_tier="40H", people_count=3, hours=Decimal("10"))],
            )
        with self.assertRaises(ValidationError):
            resolve_effective_groups(
                base,
                [HourAdjustmentInput(mode="reducir", target_tier="40H", people_count=1, hours=Decimal("90"))],
            )

    def test_total_tip_normalized_to_cents_before_division(self) -> None:
        groups = [EmployeeGroupInput("40H", people_count=2, hours_per_person=Decimal("80"), weekly_hours=40)]
        result = calculate_tips(Decimal("100.999"), groups, responsable="Juanma")
        self.assertEqual(result.total_tip, Decimal("101.00"))
        self.assertEqual(result.breakdown[0].tip_per_person, Decimal("50.50"))
        self.assertEqual(result.rounding_difference, Decimal("0.00"))

        with self.assertRaises(ValidationError):
            calculate_tips(Decimal("0.001"), groups, responsable="Juanma")


if __name__ == "__main__":
    unittest.main()
