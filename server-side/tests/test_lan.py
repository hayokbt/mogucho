"""実LANへ送信せず、広告の更新・終了と通常起動の独立性を確認する。"""
import socket
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services import lan


def test_lan_republishes_same_identity_when_ip_changes(monkeypatch):
    pytest.importorskip("zeroconf")
    records = []
    closed = []

    class Client:
        def __init__(self, **kwargs):
            self.address = kwargs["interfaces"][0]

        def register_service(self, info, **kwargs):
            records.append((info.name, info.port, info.parsed_addresses(), info.properties))

        def unregister_service(self, info):
            records.append(("withdraw", self.address))

        def close(self):
            closed.append(self.address)

    advertisement = lan.LanAdvertisement(8123, "mogucho-team-c")
    advertisement._zeroconf = Client
    addresses = iter(["192.168.1.2", "192.168.1.31", None])
    monkeypatch.setattr(lan, "local_address", lambda: next(addresses))

    class Steps:
        stopped = False

        def is_set(self):
            return self.stopped

        def wait(self, seconds):
            if len(closed) == 2:
                self.stopped = True

    advertisement._stop = Steps()
    advertisement._watch()
    publications = [r for r in records if r[0] != "withdraw"]
    assert [r[0] for r in publications] == ["mogucho-team-c._mogucho._tcp.local."] * 2
    assert [r[2] for r in publications] == [["192.168.1.2"], ["192.168.1.31"]]
    assert publications[0][1] == 8123
    assert publications[0][3] == {b"app": b"mogucho", b"api": b"v1"}
    assert closed == ["192.168.1.2", "192.168.1.31"]


def test_lan_closes_advertisement_on_shutdown(monkeypatch, tmp_path):
    calls = []

    class Advertisement:
        def __init__(self, port, name):
            calls.append((port, name))

        def start(self):
            calls.append("start")

        def close(self):
            calls.append("close")

    monkeypatch.setattr("app.main.LanAdvertisement", Advertisement)
    settings = Settings(database_path=tmp_path / "missing.db", lan_port=8000, lan_service_name="team-c")
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/v1/health").status_code == 200
        assert calls == [(8000, "team-c"), "start"]
    assert calls[-1] == "close"


def test_normal_startup_does_not_advertise(monkeypatch, tmp_path):
    def unexpected(*args):
        raise AssertionError("通常の起動ではLAN広告しない")

    monkeypatch.setattr("app.main.LanAdvertisement", unexpected)
    with TestClient(create_app(Settings(database_path=tmp_path / "missing.db"))) as client:
        assert client.get("/api/v1/health").status_code == 200


def test_route_lookup_does_not_send_packets(monkeypatch):
    class Route:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def connect(self, target): assert target == ("192.0.2.1", 9)
        def getsockname(self): return ("192.168.1.31", 30000)

    monkeypatch.setattr(socket, "socket", lambda *args: Route())
    assert lan.local_address() == "192.168.1.31"
