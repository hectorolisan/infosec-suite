#!/usr/bin/env python3

import argparse
import secrets
import sys

from rich.table import Table

from decorators import clean, console, handle_errors, print_styled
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
    print_styled(message=f"Escaneando {clean(target)}…", color="cyan")
    data = port_scanner.scan(target, vuln)

    if data["engine"] == "tcp":
        print_styled(message="Nmap no está instalado: escáner propio, sin versiones", color="yellow")
    if data["ports"]:
        table = Table("Puerto", "Servicio", "Versión", "Vulnerabilidades")
        for port in data["ports"]:
            row = (f"{port['port']}/{port['protocol']}", port["service"], port["version"], ", ".join(port["vulns"]))
            table.add_row(*map(clean, row))
        console.print(table)
    else:
        print_styled(message="Ningún puerto abierto", color="yellow")
    print_saved("scan", target, data)


@handle_errors("Error al geolocalizar la IP")
def ip(address: str | None) -> None:
    """Geolocaliza una IP o, si no se indica, la IP pública propia."""
    from src import ip_locator

    data = ip_locator.locate(ip_locator.validate_ip(address) if address is not None else "")

    table = Table(show_header=False, title="Tu IP pública" if address is None else None)
    for label, value in (
        ("IP", data["ip"]),
        ("País", data["country"]),
        ("Ciudad", f"{data['city']}, {data['region']}"),
        ("ISP", data["isp"]),
        ("Coordenadas", f"{data['latitude']}, {data['longitude']}"),
    ):
        table.add_row(label, clean(value))
    console.print(table)
    # the user's own IP is not kept: the dashboard asks for the current one
    if address is not None:
        print_saved("ip", data["ip"], data)


@handle_errors("Error al investigar el correo")
def email(address: str, username: str | None) -> None:
    """Muestra los servicios en los que está registrado un correo."""
    from src import email_osint

    address = email_osint.validate_email(address)
    if username:
        username = email_osint.validate_username(username)
    print_styled(message="Comprobando servicios…", color="cyan")
    data = email_osint.investigate(address, username)

    for domain in data["found"]:
        console.print(f"[green]+[/green] {clean(domain)}", highlight=False)
    print_styled(message=f"{len(data['found'])} servicios con cuenta de {data['checked']} comprobados", color="cyan")
    print_styled(message=f"{len(data['inconclusive'])} sin respuesta fiable", color="yellow")
    if "username_error" in data:
        print_styled(
            message=f"La búsqueda de {clean(username)} ha fallado: {clean(data['username_error'])}", color="red"
        )
    elif username:
        for profile in data["profiles"]:
            console.print(f"[green]+[/green] {clean(profile['site'])}: {clean(profile['url'])}", highlight=False)
        print_styled(message=f"{len(data['profiles'])} perfiles de {clean(username)}", color="cyan")
    print_saved("email", address, data)


@handle_errors("Error al arrancar el dashboard")
def ui(port: int) -> None:
    """Arranca el dashboard, accesible solo desde este equipo."""
    from src.web import HOST, create_app

    token = secrets.token_urlsafe(16)
    print_styled(message=f"Dashboard en http://{HOST}:{port}/?token={token} (Ctrl+C para salir)", color="green")
    # explicit: FLASK_DEBUG in the environment would turn on the debugger, which runs code
    create_app(token).run(host=HOST, port=port, debug=False)


@handle_errors("Error al borrar el historial")
def clear() -> None:
    """Borra los resultados guardados, después de confirmarlo."""
    files = storage.saved_files()
    if not files:
        print_styled(message="No hay resultados guardados", color="yellow")
        return
    answer = console.input(f"Resultados guardados: {len(files)}. ¿Borrarlos? No se pueden recuperar. (s/N) ")
    if answer.strip().lower() not in ("s", "sí", "si"):
        print_styled(message="No se ha borrado nada", color="yellow")
        return
    for path in files:
        path.unlink()
    print_styled(message=f"Resultados borrados: {len(files)}", color="green")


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

    ip_parser = commands.add_parser("ip", help="geolocaliza una IP")
    source = ip_parser.add_mutually_exclusive_group(required=True)
    source.add_argument("address", nargs="?", metavar="ip", help="IP pública")
    source.add_argument("--me", action="store_true", help="usa tu IP pública")

    email_parser = commands.add_parser("email", help="busca los servicios en los que está registrado un correo")
    email_parser.add_argument("address", metavar="correo")
    email_parser.add_argument("--username", help="busca también los perfiles de este usuario (necesita sherlock)")

    ui_parser = commands.add_parser("ui", help="arranca el dashboard web local")
    ui_parser.add_argument("--port", type=int, default=8000, help="puerto (por defecto, 8000)")

    commands.add_parser("clear", help="borra los resultados guardados")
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
        elif args.command == "ip":
            ip(args.address)
        elif args.command == "email":
            email(args.address, args.username)
        elif args.command == "clear":
            clear()
        else:
            ui(args.port)
    except KeyboardInterrupt:
        sys.exit(130)


if __name__ == "__main__":
    main()
