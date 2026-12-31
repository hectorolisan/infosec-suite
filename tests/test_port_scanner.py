import shutil
import socket
import threading
from http.server import HTTPServer, SimpleHTTPRequestHandler

import pytest

from src import port_scanner

NMAP_XML = """<?xml version="1.0"?>
<nmaprun><host><ports>
<port protocol="tcp" portid="22"><state state="open"/><service name="ssh" product="OpenSSH" version="9.6"/>
<script id="vulners" output="CVE-2024-6387 8.1 CVE-2023-38408 9.8 CVE-2024-6387"/></port>
<port protocol="tcp" portid="80"><state state="closed"/><service name="http"/></port>
<port protocol="tcp" portid="9999"><state state="open"/></port>
</ports></host></nmaprun>"""


@pytest.fixture
def open_port():
    with socket.create_server(("127.0.0.1", 0)) as server:
        yield server.getsockname()[1]


@pytest.mark.parametrize("target", ["127.0.0.1", "::1", "localhost", "scanme.nmap.org"])
def test_validate_target_accepts_hosts(target):
    assert port_scanner.validate_target(target) == target


@pytest.mark.parametrize("target", ["", "-oN", "--script=x", "a b", "a;ls", "10.0.0.0/8", "http://a.com", "a\n"])
def test_validate_target_rejects_anything_else(target):
    with pytest.raises(ValueError):
        port_scanner.validate_target(target)


def test_parse_nmap_keeps_open_ports_and_unique_cves():
    assert port_scanner.parse_nmap(NMAP_XML) == [
        {
            "port": 22,
            "protocol": "tcp",
            "service": "ssh",
            "version": "OpenSSH 9.6",
            "vulns": ["CVE-2023-38408", "CVE-2024-6387"],
        },
        {"port": 9999, "protocol": "tcp", "service": "", "version": "", "vulns": []},
    ]


def test_tcp_scan_finds_only_the_open_port(open_port):
    with socket.socket() as closed:
        closed.bind(("127.0.0.1", 0))
        ports = (open_port, closed.getsockname()[1])
        assert [p["port"] for p in port_scanner.tcp_scan("127.0.0.1", ports)] == [open_port]


def test_vuln_needs_nmap(monkeypatch):
    monkeypatch.setattr(port_scanner.shutil, "which", lambda _: None)
    with pytest.raises(RuntimeError, match="Nmap"):
        port_scanner.scan("127.0.0.1", vuln=True)


@pytest.mark.skipif(not shutil.which("nmap"), reason="nmap no está instalado")
def test_nmap_scan_with_the_real_binary():
    # a server that answers: Nmap spends minutes on a silent port
    with HTTPServer(("127.0.0.1", 8888), SimpleHTTPRequestHandler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        result = port_scanner.scan("127.0.0.1")
        server.shutdown()
    assert result["engine"] == "nmap"
    assert "SimpleHTTPServer" in next(p["version"] for p in result["ports"] if p["port"] == 8888)
    with pytest.raises(ValueError):
        port_scanner.nmap_scan("no-existe.invalid")
