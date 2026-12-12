"""Pruebas unitarias para la persistencia del último reparto."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from calculated_tip.models import SavedTipRecord  # noqa: E402
from calculated_tip.storage import TipStorage  # noqa: E402


class TestTipStorage(unittest.TestCase):
    def test_load_missing_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            storage = TipStorage(Path(tmpdir) / "ultimo_reparto.json")
            self.assertIsNone(storage.load_last_record())

    def test_save_overwrites_previous_record_only_keeping_one(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "data" / "ultimo_reparto.json"
            storage = TipStorage(path)

            first = SavedTipRecord(
                responsable="Juanma",
                total_tip="400.00",
                formatted_total="400,00 €",
                fecha="15/11/2026 22:00",
                resumen="40H (4 pers.): 100 €",
            )
            storage.save_record(first)

            loaded_first = storage.load_last_record()
            self.assertEqual(loaded_first, first)

            second = SavedTipRecord(
                responsable="Juanma",
                total_tip="600.00",
                formatted_total="600,00 €",
                fecha="30/11/2026 16:30",
                resumen="40H (7 pers.): 60 €, 30H (2 pers.): 45 €, 20H (3 pers.): 30 €",
            )
            storage.save_record(second)

            loaded_second = storage.load_last_record()
            self.assertEqual(loaded_second, second)
            self.assertNotEqual(loaded_second, first)

    def test_corrupted_json_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "ultimo_reparto.json"
            path.write_text("{corrupto", encoding="utf-8")
            storage = TipStorage(path)
            self.assertIsNone(storage.load_last_record())


if __name__ == "__main__":
    unittest.main()
