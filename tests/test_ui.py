"""Pruebas de humo e integración ligera para la interfaz Tkinter."""

from datetime import datetime
from pathlib import Path
import sys
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from calculated_tip.models import TIP_INPUT_PLACEHOLDER  # noqa: E402
from calculated_tip.storage import TipStorage  # noqa: E402
from calculated_tip.ui import TipCalculatorApp  # noqa: E402


class TestTipCalculatorUI(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.storage_path = Path(self.tmpdir.name) / "ultimo_reparto.json"
        self.root = tk.Tk()
        self.root.withdraw()

    def tearDown(self) -> None:
        try:
            self.root.destroy()
        except tk.TclError:
            pass
        self.tmpdir.cleanup()

    def test_placeholder_and_default_quincenal_hours(self) -> None:
        app = TipCalculatorApp(self.root, storage=TipStorage(self.storage_path))
        self.root.update_idletasks()

        self.assertEqual(app.tip_entry.get(), TIP_INPUT_PLACEHOLDER)
        self.assertEqual(app.get_raw_tip_input(), "")
        self.assertEqual(app._tier_rows[40].hours_var.get(), "80")
        self.assertEqual(app._tier_rows[30].hours_var.get(), "60")
        self.assertEqual(app._tier_rows[20].hours_var.get(), "40")
        self.assertEqual(app._tier_rows[10].hours_var.get(), "20")

    def test_calculate_and_persist_reloads_on_next_session(self) -> None:
        app = TipCalculatorApp(self.root, storage=TipStorage(self.storage_path))
        app.responsable_var.set("Yesti")
        app.set_tip_input("600")
        app._tier_rows[40].people_var.set("7")
        app._tier_rows[30].people_var.set("2")
        app._tier_rows[20].people_var.set("3")
        app._tier_rows[10].people_var.set("0")

        fixed_dt = datetime(2026, 11, 30, 16, 45)
        result = app.on_calculate(save=True, now=fixed_dt)
        self.assertIsNotNone(result)
        self.assertEqual(app.kpi_total_var.get(), "600,00 €")
        self.assertEqual(app.kpi_hours_var.get(), "800 h")
        self.assertEqual(app.kpi_rate_var.get(), "0,75 €/h")
        self.assertEqual(app.kpi_people_var.get(), "12")
        self.assertEqual(len(app.results_tree.get_children()), 3)

        # Simula una segunda apertura semanas después
        root2 = tk.Tk()
        root2.withdraw()
        try:
            app2 = TipCalculatorApp(root2, storage=TipStorage(self.storage_path))
            self.assertEqual(app2.prev_resp_var.get(), "Yesti")
            self.assertEqual(app2.prev_total_var.get(), "600,00 €")
            self.assertEqual(app2.prev_date_var.get(), "30/11/2026 16:45")
            self.assertIn("40H (7 pers.): 60 €", app2.prev_summary_var.get())
        finally:
            root2.destroy()

    def test_validation_shows_warning_if_responsable_missing(self) -> None:
        app = TipCalculatorApp(self.root, storage=TipStorage(self.storage_path))
        app.set_tip_input("300")
        app._tier_rows[40].people_var.set("2")

        with patch("calculated_tip.ui.messagebox.showwarning") as mock_warn:
            result = app.on_calculate(save=True)
            self.assertIsNone(result)
            mock_warn.assert_called_once()

        self.assertIsNone(TipStorage(self.storage_path).load_last_record())

    def test_preview_does_not_overwrite_saved_record(self) -> None:
        storage = TipStorage(self.storage_path)
        app = TipCalculatorApp(self.root, storage=storage)
        app.responsable_var.set("Juanma")
        app.set_tip_input("600")
        app._tier_rows[40].people_var.set("7")
        app._tier_rows[30].people_var.set("2")
        app._tier_rows[20].people_var.set("3")
        app.on_calculate(save=True, now=datetime(2026, 11, 30, 16, 30))

        # Previsualización con otros valores no debe sobrescribir lo guardado
        app.responsable_var.set("Marianela")
        app.set_tip_input("900")
        app.on_calculate(save=False, now=datetime(2026, 12, 14, 18, 0))
        self.assertEqual(app.kpi_total_var.get(), "900,00 €")
        self.assertEqual(app.prev_resp_var.get(), "Juanma")
        self.assertEqual(app.prev_total_var.get(), "600,00 €")

        saved = storage.load_last_record()
        self.assertIsNotNone(saved)
        self.assertEqual(saved.responsable, "Juanma")
        self.assertEqual(saved.formatted_total, "600,00 €")

    def test_custom_entries_period_change_and_clear_form(self) -> None:
        app = TipCalculatorApp(self.root, storage=TipStorage(self.storage_path))
        app.responsable_var.set("Marianela")
        app.set_tip_input("120")
        app._tier_rows[40].people_var.set("1")

        app.custom_label_var.set("Baja parcial")
        app.custom_people_var.set("1")
        app.custom_hours_var.set("40")
        app._add_custom_entry()

        result = app.on_calculate(save=False)
        self.assertIsNotNone(result)
        self.assertEqual(app.kpi_hours_var.get(), "120 h")
        self.assertEqual(app.kpi_rate_var.get(), "1,00 €/h")

        # Eliminar ajuste y comprobar cambio de periodo
        app.custom_listbox.selection_set(0)
        app._remove_selected_custom()
        self.assertEqual(len(app._custom_entries), 0)

        app.period_var.set("Semanal (7 días / 1 sem.)")
        app._on_period_changed(None)  # type: ignore[arg-type]
        self.assertEqual(app._tier_rows[40].hours_var.get(), "40")

        app.clear_form()
        self.assertEqual(app.get_raw_tip_input(), "")
        self.assertEqual(app.responsable_var.get(), "")
        self.assertEqual(app._tier_rows[40].hours_var.get(), "80")


if __name__ == "__main__":
    unittest.main()
