"""Punto de entrada CLI para Calculated Tip (escritorio Tkinter o vista web)."""

import argparse
from collections.abc import Sequence

from calculated_tip.ui import launch_app
from calculated_tip.web import serve_web_app


def main(argv: Sequence[str] | None = None) -> None:
    """Ejecuta la aplicación en modo escritorio (por defecto) o servidor web."""
    parser = argparse.ArgumentParser(
        prog="calculated_tip",
        description="Calculated Tip — Calculadora de propinas para restaurantes.",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="Inicia la vista web responsive accesible desde navegador, móvil y tablet.",
    )
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Dirección IP de escucha para la vista web (por defecto: 0.0.0.0).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Puerto HTTP para la vista web (por defecto: 8000).",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="No abrir automáticamente el navegador al iniciar con --web.",
    )
    args = parser.parse_args(argv)

    if args.web:
        serve_web_app(host=args.host, port=args.port, open_browser=not args.no_browser)
    else:
        launch_app()


if __name__ == "__main__":
    main()
