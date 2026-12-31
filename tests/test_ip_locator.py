import io
import json

import pytest

from src import ip_locator

IPWHOIS = {
    "success": True,
    "ip": "8.8.8.8",
    "country": "United States",
    "region": "California",
    "city": "San Jose",
    "latitude": 37.3,
    "longitude": -121.8,
    "connection": {"isp": "Google LLC"},
}
IPINFO = {
    "ip": "8.8.8.8",
    "country": "US",
    "region": "California",
    "city": "Mountain View",
    "loc": "38.0,-122.1",
    "org": "AS15169 Google LLC",
}


@pytest.fixture
def respond(monkeypatch):
    """Sustituye la red por respuestas fijas y devuelve las URL pedidas."""

    def install(responses):
        urls = []

        def fake_urlopen(url, timeout):
            urls.append(url)
            response = next(body for host, body in responses.items() if host in url)
            if isinstance(response, Exception):
                raise response
            return io.BytesIO(response if isinstance(response, bytes) else json.dumps(response).encode())

        monkeypatch.setattr(ip_locator, "urlopen", fake_urlopen)
        return urls

    return install


def test_locate_uses_the_first_provider(respond):
    urls = respond({"ipwho.is": IPWHOIS})
    assert ip_locator.locate("8.8.8.8")["city"] == "San Jose"
    assert urls == ["https://ipwho.is/8.8.8.8"]


@pytest.mark.parametrize(
    "failure",
    [
        TimeoutError(),
        {"success": False, "message": "limit"},
        {},
        IPWHOIS | {"latitude": None},
        IPWHOIS | {"longitude": "abc"},
        json.dumps(IPWHOIS).encode() + b" " * ip_locator.MAX_BYTES,
    ],
)
def test_locate_falls_back_to_the_second_provider(respond, failure):
    urls = respond({"ipwho.is": failure, "ipinfo.io": IPINFO})
    result = ip_locator.locate()
    assert (result["city"], result["latitude"], result["longitude"]) == ("Mountain View", 38.0, -122.1)
    assert urls == ["https://ipwho.is/", "https://ipinfo.io/json"]


def test_locate_fails_when_no_provider_answers(respond):
    respond({"ipwho.is": TimeoutError(), "ipinfo.io": TimeoutError()})
    with pytest.raises(ConnectionError):
        ip_locator.locate()


@pytest.mark.parametrize("ip", ["", "abc", "192.168.1.1", "127.0.0.1", "::1", "8.8.8.8/json"])
def test_validate_ip_rejects_invalid_and_private(ip):
    with pytest.raises(ValueError):
        ip_locator.validate_ip(ip)


def test_validate_ip_normalizes():
    assert ip_locator.validate_ip("2001:4860:4860:0::8888") == "2001:4860:4860::8888"
