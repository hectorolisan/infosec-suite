from datetime import datetime

from flask import Flask, Response, render_template

from src import storage
from src.ip_locator import locate

HOST = "127.0.0.1"
CSP = "; ".join(
    (
        "default-src 'none'",
        "script-src 'self'",
        "style-src 'self'",
        "font-src 'self'",
        "img-src 'self'",
        "connect-src 'self'",
        "frame-src https://www.openstreetmap.org",
        "base-uri 'none'",
        "form-action 'none'",
        "frame-ancestors 'none'",
    )
)


def format_date(value: str) -> str:
    """Muestra una fecha ISO en la hora local."""
    return f"{datetime.fromisoformat(value).astimezone():%d/%m/%Y %H:%M}"


def map_url(ip: dict) -> str:
    """Devuelve el mapa de OpenStreetMap centrado en una IP."""
    lat, lon = float(ip["latitude"]), float(ip["longitude"])
    box = f"{lon - 0.2:.4f},{lat - 0.1:.4f},{lon + 0.2:.4f},{lat + 0.1:.4f}"
    return f"https://www.openstreetmap.org/export/embed.html?bbox={box}&marker={lat:.4f},{lon:.4f}"


def create_app() -> Flask:
    """Crea el dashboard, que solo lee los resultados guardados."""
    app = Flask(__name__)
    # blocks DNS rebinding: another website must not read the results through a domain of its own
    app.config["TRUSTED_HOSTS"] = [HOST, "localhost"]
    app.add_template_filter(format_date)
    app.add_template_filter(map_url)

    @app.get("/")
    def index() -> str:
        return render_template("index.html", **{module: storage.load(module) for module in ("scan", "ip", "email")})

    # apart from the page, so that a slow provider does not block the history
    @app.get("/my-ip")
    def my_ip() -> str | tuple[str, int]:
        try:
            return render_template("ip.html", ip=locate())
        except ConnectionError:
            return "", 502

    @app.after_request
    def secure(response: Response) -> Response:
        response.headers["Content-Security-Policy"] = CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        return response

    return app
