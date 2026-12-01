"""Pruebas de integración para el servidor web y API JSON de Calculated Tip."""

import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from calculated_tip.storage import TipStorage  # noqa: E402
from calculated_tip.web import create_web_server  # noqa: E402


class TestTipWebServer(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.storage = TipStorage(Path(self.tmpdir.name) / "ultimo_reparto.json")
        self.server = create_web_server(host="127.0.0.1", port=0, storage=self.storage)
        self.port = self.server.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.tmpdir.cleanup()

    def _get_json(self, path: str) -> tuple[int, dict]:
        with urlopen(f"{self.base_url}{path}") as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def _post_json(self, path: str, payload: dict) -> tuple[int, dict]:
        body = json.dumps(payload).encode("utf-8")
        req = Request(
            f"{self.base_url}{path}",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    def test_serves_html_css_js_and_blocks_traversal(self) -> None:
        with urlopen(f"{self.base_url}/") as resp:
            html = resp.read().decode("utf-8")
            self.assertEqual(resp.status, 200)
            self.assertIn("Calculated Tip", html)
            self.assertIn("Ingresa el total de propina", html)
            self.assertIn('href="styles.css"', html)
            self.assertIn('src="app.js"', html)

        with urlopen(f"{self.base_url}/styles.css") as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("@media (max-width: 600px)", resp.read().decode("utf-8"))

        with urlopen(f"{self.base_url}/app.js") as resp:
            js = resp.read().decode("utf-8")
            self.assertEqual(resp.status, 200)
            self.assertIn("api/calculate", js)
            self.assertIn("localStorage", js)

        with urlopen(f"{self.base_url}/fonts/antonio-latin.woff2") as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers.get("Content-Type"), "font/woff2")
            self.assertGreater(len(resp.read()), 0)

        with self.assertRaises(HTTPError) as ctx:
            urlopen(f"{self.base_url}/static/../web.py")
        self.assertEqual(ctx.exception.code, 403)

        with self.assertRaises(HTTPError) as ctx_font:
            urlopen(f"{self.base_url}/fonts/../../web.py")
        self.assertEqual(ctx_font.exception.code, 403)

    def test_state_and_calculate_save_and_preview_with_reduction(self) -> None:
        status, state = self._get_json("/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(state["responsables"], ["Yesti", "Juanma", "Marianela"])
        self.assertEqual(state["default_period_key"], "quincenal")
        self.assertIsNone(state["last_record"])

        # Cálculo del ejemplo de 600 € y guardado
        status, res = self._post_json(
            "/api/calculate",
            {
                "responsable": "Juanma",
                "total_tip": "600",
                "period_key": "quincenal",
                "save": True,
                "tiers": [
                    {"label": "40H", "weekly_hours": 40, "people_count": 7, "hours_per_person": "80"},
                    {"label": "30H", "weekly_hours": 30, "people_count": 2, "hours_per_person": "60"},
                    {"label": "20H", "weekly_hours": 20, "people_count": 3, "hours_per_person": "40"},
                    {"label": "10H", "weekly_hours": 10, "people_count": 0, "hours_per_person": "20"},
                ],
                "adjustments": [],
            },
        )
        self.assertEqual(status, 200)
        self.assertTrue(res["saved"])
        self.assertEqual(res["result"]["formatted_total"], "600,00 €")
        self.assertEqual(res["result"]["formatted_rate"], "0,75 €/h")
        self.assertEqual(res["last_record"]["responsable"], "Juanma")
        self.assertEqual(len(res["last_record"]["rows"]), 3)

        # Previsualización con reducción de horas (no debe sobrescribir el guardado)
        status, preview = self._post_json(
            "/api/calculate",
            {
                "responsable": "Yesti",
                "total_tip": "500",
                "period_key": "quincenal",
                "save": False,
                "tiers": [
                    {"label": "40H", "weekly_hours": 40, "people_count": 3, "hours_per_person": "80"},
                ],
                "adjustments": [
                    {
                        "mode": "reducir",
                        "target_tier": "40H",
                        "people_count": 1,
                        "hours": "20",
                        "label": "Baja",
                    }
                ],
            },
        )
        self.assertEqual(status, 200)
        self.assertFalse(preview["saved"])
        self.assertEqual(preview["result"]["formatted_rate"], "2,27 €/h")
        self.assertEqual(preview["last_record"]["responsable"], "Juanma")
        self.assertEqual(preview["last_record"]["formatted_total"], "600,00 €")

    def test_validation_error_returns_400(self) -> None:
        status, err = self._post_json(
            "/api/calculate",
            {
                "responsable": "",
                "total_tip": "100",
                "period_key": "quincenal",
                "tiers": [{"label": "40H", "weekly_hours": 40, "people_count": 1, "hours_per_person": "80"}],
            },
        )
        self.assertEqual(status, 400)
        self.assertIn("responsable", err["error"].lower())


if __name__ == "__main__":
    unittest.main()
