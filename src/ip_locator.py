import json
from ipaddress import ip_address
from urllib.request import urlopen

TIMEOUT = 5
MAX_BYTES = 65536


def from_ipwhois(data: dict) -> dict:
    """Adapta la respuesta de ipwho.is."""
    # it reports errors with status 200
    if not data["success"]:
        raise ValueError(data.get("message", "respuesta sin datos"))
    return {
        "ip": data["ip"],
        "country": data["country"],
        "region": data["region"],
        "city": data["city"],
        "isp": data["connection"]["isp"],
        "latitude": float(data["latitude"]),
        "longitude": float(data["longitude"]),
    }


def from_ipinfo(data: dict) -> dict:
    """Adapta la respuesta de ipinfo.io."""
    latitude, longitude = map(float, data["loc"].split(","))
    return {
        "ip": data["ip"],
        "country": data["country"],
        "region": data["region"],
        "city": data["city"],
        "isp": data["org"],
        "latitude": latitude,
        "longitude": longitude,
    }


# without an IP in the URL, both locate the caller
PROVIDERS = (
    ("https://ipwho.is/{ip}", from_ipwhois),
    ("https://ipinfo.io/{ip}/json", from_ipinfo),
)


def validate_ip(ip: str) -> str:
    """Acepta solo una IP pública."""
    try:
        address = ip_address(ip)
    except ValueError as e:
        raise ValueError("La IP no es válida") from e
    if not address.is_global:
        raise ValueError("La IP es privada o reservada: no tiene geolocalización")
    return str(address)


def locate(ip: str = "") -> dict:
    """Geolocaliza una IP o, si no se indica, la IP pública de quien ejecuta la herramienta."""
    for url, parse in PROVIDERS:
        try:
            # ipinfo.io serves the caller at /json, not at //json
            with urlopen(url.format(ip=ip).replace("//json", "/json"), timeout=TIMEOUT) as response:
                body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise ValueError("respuesta demasiado grande")
            return parse(json.loads(body))
        except (OSError, ValueError, KeyError, TypeError):
            # next provider: this one is down, rate limited or has no data
            continue
    raise ConnectionError("Ningún servicio de geolocalización ha respondido con datos")
