#!/usr/bin/env python3

import argparse
import sys


def build_parser() -> argparse.ArgumentParser:
    """Define los comandos de la herramienta."""
    parser = argparse.ArgumentParser(
        prog="python main.py",
        description="Reconocimiento de red, geolocalización de IP y OSINT de email en local.",
        epilog="Úsala solo en equipos y cuentas propios o con autorización explícita.",
    )
    parser.add_subparsers(dest="command", required=True, metavar="comando")
    return parser


def main() -> None:
    """Función principal que maneja la ejecución del script."""
    # redirected output on Windows uses an encoding without these characters
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    build_parser().parse_args()


if __name__ == "__main__":
    main()
