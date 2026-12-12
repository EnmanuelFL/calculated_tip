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
        app.responsable_var.set("Juanma")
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
            self.assertEqual(app2.prev_resp_var.get(), "Juanma")
            self.assertEqual(app2.prev_total_var.get(), "600,00 €")
            self.assertEqual(app2.prev_date_var.get(), "30/11/2026 16:45")
            prev_rows = app2.prev_tree.get_children()
            self.assertEqual(len(prev_rows), 3)
            first_row = app2.prev_tree.item(prev_rows[0], "values")
            self.assertEqual(first_row[0], "40H")
            self.assertEqual(str(first_row[1]), "7")
            self.assertEqual(first_row[3], "60,00 €")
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
        app.set_tip_input("240")
        app._tier_rows[40].people_var.set("2")

        # Reducción por baja: 1 persona de 40H reduce 20 h (80 -> 60 h). Quedan 1*80 + 1*60 = 140 h
        app.custom_mode_var.set("reducir")
        app._on_custom_mode_changed()
        app.custom_tier_var.set("40H")
        app.custom_label_var.set("Baja parcial")
        app.custom_people_var.set("1")
        app.custom_hours_var.set("20")
        app._add_custom_entry()

        # Además añade 1 persona extra de 100 h -> total 240 h (1,00 €/h)
        app.custom_mode_var.set("sumar")
        app._on_custom_mode_changed()
        app.custom_label_var.set("Refuerzo")
        app.custom_people_var.set("1")
        app.custom_hours_var.set("100")
        app._add_custom_entry()

        result = app.on_calculate(save=False)
        self.assertIsNotNone(result)
        self.assertEqual(app.kpi_hours_var.get(), "240 h")
        self.assertEqual(app.kpi_rate_var.get(), "1,00 €/h")
        self.assertEqual(str(app.btn_remove_custom.cget("state")), "normal")

        # Eliminar ajustes incluso limpiando la selección manual debe funcionar con Quitar
        app.custom_listbox.selection_clear(0, tk.END)
        app._remove_selected_custom()
        self.assertEqual(len(app._custom_entries), 1)
        app._remove_selected_custom()
        self.assertEqual(len(app._custom_entries), 0)
        self.assertEqual(str(app.btn_remove_custom.cget("state")), "disabled")

        app.period_var.set("Semanal (7 días / 1 sem.)")
        app._on_period_changed(None)  # type: ignore[arg-type]
        self.assertEqual(app._tier_rows[40].hours_var.get(), "40")

        app.clear_form()
        self.assertEqual(app.get_raw_tip_input(), "")
        self.assertEqual(app.responsable_var.get(), "")
        self.assertEqual(app._tier_rows[40].hours_var.get(), "80")
        self.assertEqual(app.custom_mode_var.get(), "reducir")

    def test_reset_standard_hours_and_uniform_tier_styles(self) -> None:
        app = TipCalculatorApp(self.root, storage=TipStorage(self.storage_path))
        fonts = {str(app._tier_rows[tier].title_label.cget("font")) for tier in (40, 30, 20, 10)}
        self.assertEqual(len(fonts), 1)

        app._tier_rows[40].people_var.set("7")
        app._tier_rows[40].hours_var.set("72")
        app._tier_rows[40].hours_customized = True
        app._tier_rows[20].people_var.set("3")

        app._reset_standard_hours()
        self.assertEqual(app._tier_rows[40].people_var.get(), "0")
        self.assertEqual(app._tier_rows[40].hours_var.get(), "80")
        self.assertEqual(app._tier_rows[20].people_var.get(), "0")
        self.assertFalse(app._tier_rows[40].hours_customized)

    def test_responsive_breakpoints_desktop_tablet_mobile(self) -> None:
        app = TipCalculatorApp(self.root, storage=TipStorage(self.storage_path))

        app._apply_responsive_layout(1100)
        self.assertEqual(app._layout_mode, "desktop")

        app._apply_responsive_layout(768)
        self.assertEqual(app._layout_mode, "tablet")

        app._apply_responsive_layout(375)
        self.root.update_idletasks()
        self.assertEqual(app._layout_mode, "mobile")
        self.assertLessEqual(app.outer.winfo_reqwidth(), 380)

    def test_clean_listbox_format_and_long_note_fit_and_carousel(self) -> None:
        app = TipCalculatorApp(self.root, storage=TipStorage(self.storage_path))
        app.responsable_var.set("Juanma")
        app.set_tip_input("600")
        app._tier_rows[40].people_var.set("3")

        app.custom_mode_var.set("reducir")
        app.custom_tier_var.set("40H")
        app.custom_people_var.set("1")
        app.custom_hours_var.set("3")
        app.custom_label_var.set("baja por enfermedad")
        app._add_custom_entry()

        listbox_text = app.custom_listbox.get(0)
        self.assertFalse(listbox_text.startswith("["))
        self.assertEqual(listbox_text, "40H: -3 h × 1 pers. (baja por enfermedad)")

        app.on_calculate(save=True)
        self.root.update_idletasks()

        # En escritorio (1100 px) el texto completo debe caber sin recortarse
        col_width = int(app.results_tree.column("grupo", "width"))
        adj_item = app.results_tree.get_children()[1]
        adj_label = str(app.results_tree.item(adj_item, "values")[0])
        self.assertEqual(adj_label, "40H (-3 h · baja por enfermedad)")
        self.assertTrue(app._tree_label_fits(adj_label, col_width))

        # Si el texto supera el ancho de columna (p. ej. vista móvil estrecha), el carrusel avanza
        app._apply_responsive_layout(375)
        app._tree_marquee_state[app.results_tree][adj_item]["pause"] = 0
        app._tick_tree_marquee()
        scrolled_label = str(app.results_tree.set(adj_item, "grupo"))
        self.assertTrue(scrolled_label.startswith("0H (-3 h"))

    def test_switching_to_reduce_allows_changing_tier_with_one_click(self) -> None:
        app = TipCalculatorApp(self.root, storage=TipStorage(self.storage_path))
        app._tier_rows[30].people_var.set("2")

        app.custom_mode_var.set("sumar")
        self.root.update_idletasks()
        self.assertEqual(app.custom_tier_frame.winfo_manager(), "")

        app.custom_mode_var.set("reducir")
        self.root.update_idletasks()
        self.assertNotEqual(app.custom_tier_frame.winfo_manager(), "")

        # Clic en el botón de 30H
        app.custom_tier_buttons[1].invoke()
        self.assertEqual(app.custom_tier_var.get(), "30H")

        app.custom_people_var.set("1")
        app.custom_hours_var.set("10")
        app._add_custom_entry()
        self.assertEqual(app.custom_listbox.get(0), "30H: -10 h × 1 pers.")

    def test_open_web_view_starts_and_closes_cleanly(self) -> None:
        app = TipCalculatorApp(self.root, storage=TipStorage(self.storage_path))
        try:
            url = app.open_web_view(open_browser=False, show_info=False)
            self.assertTrue(url.startswith("http://127.0.0.1:"))
            self.assertIsNotNone(app._web_server)
            self.assertEqual(app.web_btn.cget("text"), "Vista Web activa")
        finally:
            if app._web_server is not None:
                app._web_server.shutdown()
                app._web_server.server_close()
                app._web_server = None


if __name__ == "__main__":
    unittest.main()
