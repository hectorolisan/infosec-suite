from datetime import datetime
from secrets import compare_digest

from flask import Flask, Response, redirect, render_template, request, url_for

from src import storage
from src.ip_locator import locate

HOST = "127.0.0.1"
COOKIE = "infosec_token"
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


def create_app(token: str) -> Flask:
    """Crea el dashboard, que solo lee los resultados guardados y exige el token."""
    app = Flask(__name__)
    # blocks DNS rebinding: another website must not read the results through a domain of its own
    app.config["TRUSTED_HOSTS"] = [HOST, "localhost"]
    app.add_template_filter(format_date)
    app.add_template_filter(map_url)

    def is_valid(value: str) -> bool:
        # compare_digest only takes str if it is ASCII
        return compare_digest(value.encode(), token.encode())

    # 127.0.0.1 is shared by every account of the computer
    @app.before_request
    def authenticate() -> Response | tuple[str, int] | None:
        # untrusted hosts and unknown pages keep their own error
        if request.routing_exception:
            return None
        if is_valid(request.args.get("token", "")):
            # takes the token out of the address bar
            response = redirect(url_for("index"))
            response.set_cookie(COOKIE, token, httponly=True, samesite="Strict")
            return response
        if is_valid(request.cookies.get(COOKIE, "")):
            return None
        return "Abre el dashboard con el enlace que muestra la terminal.", 403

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
        # the results must not stay in the browser cache
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        return response

    return app
