#!/usr/bin/env python3

import argparse
import sys

from rich.markup import escape
from rich.table import Table

from decorators import console, handle_errors, print_styled
from src import storage


def print_saved(module: str, target: str, data: dict) -> None:
    """Guarda un resultado y muestra dónde."""
    path = storage.save(module, target, data)
    print_styled(message=f"✓ Resultado guardado en: output/{path.name}\n", color="green")


@handle_errors("Error al escanear los puertos")
def scan(target: str, vuln: bool) -> None:
    """Escanea los puertos de un equipo y muestra los abiertos."""
    from src import port_scanner

    target = port_scanner.validate_target(target)
    print_styled(message=f"Escaneando {escape(target)}…", color="cyan")
    data = port_scanner.scan(target, vuln)

    if data["engine"] == "tcp":
        print_styled(message="Nmap no está instalado: escáner propio, sin versiones", color="yellow")
    if data["ports"]:
        table = Table("Puerto", "Servicio", "Versión", "Vulnerabilidades")
        for port in data["ports"]:
            row = (f"{port['port']}/{port['protocol']}", port["service"], port["version"], ", ".join(port["vulns"]))
            table.add_row(*map(escape, row))
        console.print(table)
    else:
        print_styled(message="Ningún puerto abierto", color="yellow")
    print_saved("scan", target, data)


def build_parser() -> argparse.ArgumentParser:
    """Define los comandos de la herramienta."""
    parser = argparse.ArgumentParser(
        prog="python main.py",
        description="Reconocimiento de red, geolocalización de IP y OSINT de email en local.",
        epilog="Úsala solo en equipos y cuentas propios o con autorización explícita.",
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="comando")

    scan_parser = commands.add_parser("scan", help="escanea los puertos de un equipo")
    scan_parser.add_argument("target", help="IP o nombre de host")
    scan_parser.add_argument("--vuln", action="store_true", help="busca vulnerabilidades (necesita Nmap, más lento)")

    return parser


def main() -> None:
    """Función principal que maneja la ejecución del script."""
    # redirected output on Windows uses an encoding without these characters
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    args = build_parser().parse_args()
    try:
        if args.command == "scan":
            scan(args.target, args.vuln)
    except KeyboardInterrupt:
        sys.exit(130)


if __name__ == "__main__":
    main()
