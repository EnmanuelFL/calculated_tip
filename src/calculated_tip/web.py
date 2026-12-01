"""Servidor HTTP local y API JSON para la vista web responsive de Calculated Tip."""

from dataclasses import asdict
from decimal import Decimal
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import socket
import threading
from typing import Any
import webbrowser

from calculated_tip.calculator import (
    ValidationError,
    calculate_tips,
    default_period_hours,
    format_eur,
    format_hourly_rate,
    format_hours,
    parse_decimal_input,
    parse_people_count,
    parse_saved_breakdown_rows,
    resolve_effective_groups,
    result_to_saved_record,
)
from calculated_tip.models import (
    DEFAULT_PERIOD_KEY,
    PERIOD_OPTIONS,
    RESPONSABLES,
    STANDARD_WEEKLY_TIERS,
    TIP_INPUT_PLACEHOLDER,
    EmployeeGroupInput,
    HourAdjustmentInput,
    SavedTipRecord,
)
from calculated_tip.storage import TipStorage

WEB_ASSETS_DIR = Path(__file__).resolve().parents[2] / "docs"

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
}


def serialize_saved_record(record: SavedTipRecord | None) -> dict[str, Any] | None:
    """Convierte SavedTipRecord en un diccionario JSON listo para la vista tabular."""
    if record is None:
        return None
    data = asdict(record)
    data["rows"] = [
        {
            "label": row[0],
            "people_count": row[1],
            "hours_per_person": row[2],
            "tip_per_person": row[3],
            "group_total_tip": row[4],
        }
        for row in parse_saved_breakdown_rows(record)
    ]
    return data


def build_initial_state(storage: TipStorage) -> dict[str, Any]:
    """Construye la configuración inicial y el último reparto guardado para el cliente web."""
    last_record = storage.load_last_record()
    return {
        "responsables": list(RESPONSABLES),
        "default_period_key": DEFAULT_PERIOD_KEY,
        "tip_placeholder": TIP_INPUT_PLACEHOLDER,
        "periods": [
            {
                "key": opt.key,
                "label": opt.label,
                "weeks_multiplier": float(opt.weeks_multiplier),
            }
            for opt in PERIOD_OPTIONS.values()
        ],
        "tiers": [
            {
                "weekly_hours": wh,
                "label": f"{wh}H",
                "default_hours": float(default_period_hours(wh, DEFAULT_PERIOD_KEY)),
            }
            for wh in STANDARD_WEEKLY_TIERS
        ],
        "last_record": serialize_saved_record(last_record),
    }


def process_calculate_payload(
    payload: dict[str, Any],
    storage: TipStorage,
    storage_lock: threading.Lock,
) -> dict[str, Any]:
    """Valida, calcula y opcionalmente guarda un reparto desde una petición JSON."""
    if not isinstance(payload, dict):
        raise ValidationError("El cuerpo de la petición debe ser un objeto JSON.")

    total_tip = parse_decimal_input(str(payload.get("total_tip", "")), "Total de propina")
    responsable = str(payload.get("responsable", ""))
    period_key = str(payload.get("period_key", DEFAULT_PERIOD_KEY))
    save = bool(payload.get("save", True))

    raw_tiers = payload.get("tiers")
    if not isinstance(raw_tiers, list):
        raise ValidationError("Debes enviar la configuración de jornadas.")

    tier_groups: list[EmployeeGroupInput] = []
    for item in raw_tiers:
        if not isinstance(item, dict):
            raise ValidationError("Formato de jornada no válido.")
        label = str(item.get("label", "")).strip()
        weekly_raw = item.get("weekly_hours")
        weekly_hours = int(weekly_raw) if weekly_raw is not None else None
        people = parse_people_count(str(item.get("people_count", 0)), f"Personas de {label}")
        if people == 0:
            tier_groups.append(
                EmployeeGroupInput(
                    label=label,
                    people_count=0,
                    hours_per_person=parse_decimal_input("0", "Horas", allow_zero=True),
                    weekly_hours=weekly_hours,
                )
            )
        else:
            hours = parse_decimal_input(
                str(item.get("hours_per_person", "")),
                f"Horas reales ({label})",
            )
            tier_groups.append(
                EmployeeGroupInput(
                    label=label,
                    people_count=people,
                    hours_per_person=hours,
                    weekly_hours=weekly_hours,
                )
            )

    raw_adjustments = payload.get("adjustments") or []
    if not isinstance(raw_adjustments, list):
        raise ValidationError("Formato de ajustes no válido.")

    adjustments: list[HourAdjustmentInput] = []
    for adj in raw_adjustments:
        if not isinstance(adj, dict):
            raise ValidationError("Formato de ajuste no válido.")
        mode = str(adj.get("mode", "")).strip()
        people = parse_people_count(str(adj.get("people_count", 0)), "Personas (ajuste)")
        hours_field = "Horas a reducir" if mode == "reducir" else "Horas extra"
        hours = parse_decimal_input(str(adj.get("hours", "")), hours_field)
        label = str(adj.get("label", "")).strip()
        target_tier_raw = adj.get("target_tier")
        target_tier = str(target_tier_raw).strip() if target_tier_raw else None
        adjustments.append(
            HourAdjustmentInput(
                mode=mode,
                people_count=people,
                hours=hours,
                label=label,
                target_tier=target_tier,
            )
        )

    effective_groups = resolve_effective_groups(tier_groups, adjustments)
    result = calculate_tips(
        total_tip=total_tip,
        groups=effective_groups,
        responsable=responsable,
        period_key=period_key,
    )

    with storage_lock:
        if save:
            record = result_to_saved_record(result)
            storage.save_record(record)
        else:
            record = storage.load_last_record()

    return {
        "saved": save,
        "result": {
            "responsable": result.responsable,
            "period_key": result.period_key,
            "period_label": result.period_label,
            "formatted_total": format_eur(result.total_tip),
            "formatted_hours": format_hours(result.total_hours),
            "formatted_rate": format_hourly_rate(result.hourly_rate),
            "total_people": result.total_people,
            "formatted_distributed": format_eur(result.total_distributed),
            "has_rounding_diff": result.rounding_difference != Decimal("0.00"),
            "formatted_rounding_diff": format_eur(result.rounding_difference),
            "rounding_diff_positive": result.rounding_difference > 0,
            "calculated_at": result.calculated_at.strftime("%d/%m/%Y %H:%M"),
            "breakdown": [
                {
                    "label": item.label,
                    "people_count": item.people_count,
                    "hours_per_person": format_hours(item.hours_per_person),
                    "tip_per_person": format_eur(item.tip_per_person),
                    "group_total_tip": format_eur(item.group_total_tip),
                }
                for item in result.breakdown
            ],
        },
        "last_record": serialize_saved_record(record),
    }


class TipWebRequestHandler(BaseHTTPRequestHandler):
    """Manejador HTTP para la aplicación web y endpoints JSON."""

    def __init__(
        self,
        *args: Any,
        storage: TipStorage,
        storage_lock: threading.Lock,
        assets_dir: Path = WEB_ASSETS_DIR,
        **kwargs: Any,
    ) -> None:
        self.storage = storage
        self.storage_lock = storage_lock
        self.assets_dir = assets_dir
        super().__init__(*args, **kwargs)

    def log_message(self, format: str, *args: Any) -> None:
        """Silencia logs HTTP por defecto para mantener limpia la consola."""
        return

    def _send_json(self, status: int, data: dict[str, Any]) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, file_path: Path) -> None:
        resolved_base = self.assets_dir.resolve()
        resolved_target = file_path.resolve()
        if resolved_base not in resolved_target.parents and resolved_target != resolved_base:
            self.send_error(HTTPStatus.FORBIDDEN)
            return
        if not resolved_target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        content = resolved_target.read_bytes()
        content_type = CONTENT_TYPES.get(resolved_target.suffix.lower(), "application/octet-stream")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            self._send_file(self.assets_dir / "index.html")
            return
        if path in ("/styles.css", "/app.js"):
            self._send_file(self.assets_dir / path.lstrip("/"))
            return
        if path.startswith("/static/") or path.startswith("/fonts/"):
            rel = path.removeprefix("/static/").lstrip("/")
            self._send_file(self.assets_dir / rel)
            return
        if path == "/api/state":
            with self.storage_lock:
                state = build_initial_state(self.storage)
            self._send_json(HTTPStatus.OK, state)
            return
        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path != "/api/calculate":
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Cabecera Content-Length inválida."})
            return

        if length <= 0 or length > 1_000_000:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Petición vacía o demasiado grande."})
            return

        try:
            raw = self.rfile.read(length).decode("utf-8")
            payload = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "JSON no válido."})
            return

        try:
            response = process_calculate_payload(payload, self.storage, self.storage_lock)
        except ValidationError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        self._send_json(HTTPStatus.OK, response)


def get_local_ip() -> str:
    """Obtiene la IP local de la red para acceder desde móvil o tablet."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def create_web_server(
    host: str = "0.0.0.0",
    port: int = 8000,
    storage: TipStorage | None = None,
) -> ThreadingHTTPServer:
    """Crea la instancia del servidor web multihilo compartiendo almacenamiento."""
    tip_storage = storage or TipStorage()
    storage_lock = threading.Lock()
    handler = partial(
        TipWebRequestHandler,
        storage=tip_storage,
        storage_lock=storage_lock,
    )
    return ThreadingHTTPServer((host, port), handler)


def serve_web_app(
    host: str = "0.0.0.0",
    port: int = 8000,
    storage_path: str | None = None,
    open_browser: bool = True,
) -> None:
    """Inicia el servidor web y muestra las URLs local y de red para móvil/tablet."""
    storage = TipStorage(storage_path) if storage_path else TipStorage()
    server = create_web_server(host=host, port=port, storage=storage)
    actual_port = server.server_address[1]
    local_url = f"http://127.0.0.1:{actual_port}"
    lan_ip = get_local_ip()
    lan_url = f"http://{lan_ip}:{actual_port}"

    print(f"Calculated Tip (Vista Web) activo en:")
    print(f"  - Este equipo:      {local_url}")
    if host == "0.0.0.0" and lan_ip != "127.0.0.1":
        print(f"  - Móvil / Tablet:   {lan_url}  (en la misma red Wi-Fi)")
    print("Pulsa Ctrl+C para detener el servidor.")

    if open_browser:
        webbrowser.open(local_url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
