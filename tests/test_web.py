import pytest

from src import storage, web

IP = {
    "ip": "203.0.113.7",
    "country": "España",
    "region": "Madrid",
    "city": "Madrid",
    "isp": "<script>alert(1)</script>",
    "latitude": 40.4168,
    "longitude": -3.7038,
}


@pytest.fixture
def client():
    return web.create_app().test_client()


def test_index_without_results(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.text.count("Sin resultados todavía") == 3


def test_index_shows_the_saved_results_escaped(client):
    storage.save("ip", "203.0.113.7", IP)
    port = {"port": 22, "protocol": "tcp", "service": "ssh", "version": "OpenSSH 9.6", "vulns": ["CVE-2024-6387"]}
    storage.save("scan", "localhost", {"engine": "nmap", "vuln": True, "ports": [port]})
    profiles = [{"site": "GitHub", "url": "https://github.com/ana"}]
    data = {"checked": 118, "found": ["spotify.com"], "inconclusive": ["ebay.com"]}
    storage.save("email", "ana@example.com", data | {"username": "ana", "profiles": profiles})

    html = client.get("/").text

    for text in ("203.0.113.7", "22/tcp", "CVE-2024-6387", "spotify.com", "1 de 118", "https://github.com/ana"):
        assert text in html
    assert "<script>alert(1)" not in html


def test_my_ip(client, monkeypatch):
    monkeypatch.setattr(web, "locate", lambda: IP)
    html = client.get("/my-ip").text
    assert "203.0.113.7" in html
    assert "marker=40.4168,-3.7038" in html


def test_my_ip_when_no_provider_answers(client, monkeypatch):
    def fail():
        raise ConnectionError

    monkeypatch.setattr(web, "locate", fail)
    assert client.get("/my-ip").status_code == 502


def test_other_hosts_are_rejected(client):
    assert client.get("/", base_url="http://rebinding.example").status_code == 400
    assert client.get("/", base_url="http://localhost:8000").status_code == 200


def test_security_headers(client):
    headers = client.get("/").headers
    assert "default-src 'none'" in headers["Content-Security-Policy"]
    assert headers["X-Content-Type-Options"] == "nosniff"
