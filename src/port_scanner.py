import os
import re
import socket
import subprocess
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from ipaddress import ip_address

# system ports plus the usual databases, panels and development servers
COMMON_PORTS = (
    *range(1, 1025),
    *(1433, 1521, 2049, 2375, 3000, 3306, 3389, 5000, 5432, 5900, 5985, 6379),
    *(8000, 8080, 8443, 8888, 9000, 9200, 11211, 27017),
)
CONNECT_TIMEOUT = 1
NMAP_TIMEOUT = 900
HOSTNAME = re.compile(r"(?=.{1,253}$)[a-z0-9_]([a-z0-9_-]{0,62})(\.[a-z0-9_]([a-z0-9_-]{0,62}))*\.?", re.IGNORECASE)
CVE = re.compile(r"CVE-\d{4}-\d{4,}")


def validate_target(target: str) -> str:
    """Acepta solo una IP o un nombre de host: el valor llega a la línea de comandos de Nmap."""
    try:
        return str(ip_address(target))
    except ValueError:
        if HOSTNAME.fullmatch(target):
            return target
    raise ValueError("El objetivo debe ser una IP o un nombre de host")


def find_nmap() -> str | None:
    """Busca Nmap en las carpetas del PATH."""
    # neither shutil.which nor a bare name: on Windows both try the current directory first
    name = "nmap.exe" if os.name == "nt" else "nmap"
    for folder in os.get_exec_path():
        path = os.path.join(folder, name)
        if os.path.isabs(folder) and os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None


def parse_nmap(xml: str) -> list[dict]:
    """Extrae los puertos abiertos del XML de Nmap."""
    ports = []
    for port in ET.fromstring(xml).iterfind("host/ports/port"):
        if port.find("state").get("state") != "open":
            continue
        service = port.find("service")
        info = service.attrib if service is not None else {}
        output = " ".join(script.get("output", "") for script in port.iterfind("script"))
        ports.append(
            {
                "port": int(port.get("portid")),
                "protocol": port.get("protocol"),
                "service": info.get("name", ""),
                "version": " ".join(filter(None, (info.get("product"), info.get("version")))),
                "vulns": sorted(set(CVE.findall(output))),
            }
        )
    return ports


def nmap_scan(nmap: str, target: str, vuln: bool = False) -> list[dict]:
    """Escanea con Nmap los 1000 puertos más comunes y detecta versiones."""
    # -Pn: a host that blocks ping would show as having no open ports
    command = [nmap, "-sV", "-T4", "-Pn", "-oX", "-"]
    if vuln:
        command += ["--script", "vuln"]
    if ":" in target:
        command.append("-6")
    result = subprocess.run(
        [*command, target], capture_output=True, encoding="utf-8", errors="replace", timeout=NMAP_TIMEOUT
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Nmap ha fallado")
    # an unknown host also exits with 0
    if "Failed to resolve" in result.stderr:
        raise ValueError("No se ha podido resolver el nombre de host")
    return parse_nmap(result.stdout)


def service_name(port: int) -> str:
    """Devuelve el servicio habitual de un puerto."""
    try:
        return socket.getservbyport(port, "tcp")
    except OSError:
        return ""


def tcp_scan(target: str, ports: tuple[int, ...] = COMMON_PORTS) -> list[dict]:
    """Escanea por conexión TCP, sin detectar versiones."""
    try:
        address = socket.getaddrinfo(target, None, type=socket.SOCK_STREAM)[0][4][0]
    except socket.gaierror as e:
        raise ValueError("No se ha podido resolver el nombre de host") from e

    def is_open(port: int) -> bool:
        try:
            with socket.create_connection((address, port), timeout=CONNECT_TIMEOUT):
                return True
        except OSError:
            return False

    with ThreadPoolExecutor(max_workers=100) as pool:
        found = [port for port, is_up in zip(ports, pool.map(is_open, ports), strict=True) if is_up]
    return [
        {"port": port, "protocol": "tcp", "service": service_name(port), "version": "", "vulns": []} for port in found
    ]


def scan(target: str, vuln: bool = False) -> dict:
    """Escanea un equipo con Nmap o, si no está instalado, con el escáner propio."""
    if nmap := find_nmap():
        return {"engine": "nmap", "vuln": vuln, "ports": nmap_scan(nmap, target, vuln)}
    if vuln:
        raise RuntimeError("--vuln necesita Nmap: https://nmap.org/download")
    return {"engine": "tcp", "vuln": False, "ports": tcp_scan(target)}
