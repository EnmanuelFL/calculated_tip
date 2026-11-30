"""Persistencia local del último reparto de propinas guardado."""

from dataclasses import asdict
import json
import os
from pathlib import Path

from calculated_tip.models import SavedTipRecord

DEFAULT_STORAGE_PATH = Path(__file__).resolve().parents[2] / "data" / "ultimo_reparto.json"
REQUIRED_FIELDS = ("responsable", "total_tip", "formatted_total", "fecha", "resumen")


class TipStorage:
    """Gestiona la lectura y escritura del último reparto guardado (solo un registro)."""

    def __init__(self, file_path: Path | str | None = None) -> None:
        self.file_path = Path(file_path) if file_path is not None else DEFAULT_STORAGE_PATH

    def load_last_record(self) -> SavedTipRecord | None:
        """Carga el último reparto guardado o devuelve None si no existe o es inválido."""
        if not self.file_path.exists():
            return None

        try:
            raw_text = self.file_path.read_text(encoding="utf-8")
            payload = json.loads(raw_text)
        except (OSError, json.JSONDecodeError):
            return None

        if not isinstance(payload, dict):
            return None

        if not all(isinstance(payload.get(key), str) and payload.get(key) for key in REQUIRED_FIELDS):
            return None

        raw_breakdown = payload.get("breakdown")
        breakdown_tuple: tuple[dict[str, str | int], ...] = ()
        if isinstance(raw_breakdown, list):
            breakdown_tuple = tuple(item for item in raw_breakdown if isinstance(item, dict))

        return SavedTipRecord(
            responsable=payload["responsable"],
            total_tip=payload["total_tip"],
            formatted_total=payload["formatted_total"],
            fecha=payload["fecha"],
            resumen=payload["resumen"],
            period_label=str(payload.get("period_label") or "Quincenal (15 días / 2 sem.)"),
            total_hours=str(payload.get("total_hours") or ""),
            hourly_rate=str(payload.get("hourly_rate") or ""),
            breakdown=breakdown_tuple,
        )

    def save_record(self, record: SavedTipRecord) -> None:
        """Guarda el reparto actual sobrescribiendo el anterior (solo conserva el último)."""
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.file_path.with_suffix(".json.tmp")
        data = asdict(record)
        data["breakdown"] = list(record.breakdown)
        temp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temp_path, self.file_path)

    def clear(self) -> None:
        """Elimina el registro guardado si existe."""
        if self.file_path.exists():
            self.file_path.unlink()
