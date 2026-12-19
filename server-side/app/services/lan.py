"""開発用LANのDNS-SD広告。IP変更時は同じ名前で再登録する。"""
import logging
import hashlib
import re
import socket
from threading import Event, Thread

SERVICE_TYPE = "_mogucho._tcp.local."
logger = logging.getLogger(__name__)


def default_service_name() -> str:
    host = re.sub(r"[^a-zA-Z0-9-]", "-", socket.gethostname().split(".")[0])
    return "mogucho-" + (host[:48] or "pc")


def local_address() -> str | None:
    # UDP connectは経路を選ぶだけでパケットを送らない。インターネット接続は不要。
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:
            route.connect(("192.0.2.1", 9))
            address = route.getsockname()[0]
        return address if not address.startswith("127.") and address != "0.0.0.0" else None
    except OSError:
        return None


class LanAdvertisement:
    def __init__(self, port: int, name: str | None = None):
        # 任意依存はLAN起動時だけ必要。通常起動・テストではインポートしない。
        from zeroconf import IPVersion, ServiceInfo, Zeroconf

        self._zeroconf = Zeroconf
        self._service_info = ServiceInfo
        self._ip_version = IPVersion.V4Only
        self.name = name or default_service_name()
        if not 1 <= port <= 65535 or not 1 <= len(self.name.encode("utf-8")) <= 63:
            raise ValueError("LANのポートまたはサーバー名が不正です")
        self.port = port
        self._stop = Event()
        self._thread: Thread | None = None
        self._client = None
        self._info = None

    def start(self) -> None:
        self._thread = Thread(target=self._watch, name="mogucho-lan", daemon=True)
        self._thread.start()

    def _withdraw(self) -> None:
        if self._client is not None:
            try:
                if self._info is not None:
                    self._client.unregister_service(self._info)
            except Exception:
                logger.warning("LAN広告の取消を送信できませんでした。")
            finally:
                client = self._client
                self._client = None
                self._info = None
                client.close()

    def _publish(self, address: str) -> None:
        self._client = self._zeroconf(interfaces=[address], ip_version=self._ip_version)
        # 同じホスト名のPCも、明示したサービス名が違えば区別する。
        host_id = hashlib.sha256(self.name.encode("utf-8")).hexdigest()[:20]
        info = self._service_info(
            SERVICE_TYPE, f"{self.name}.{SERVICE_TYPE}",
            addresses=[socket.inet_aton(address)], port=self.port,
            properties={"app": "mogucho", "api": "v1"},
            server=f"mogucho-{host_id}.local.",
        )
        # 名前の競合では勝手に別名へ変えず、ログで起動者へ通知する。
        self._client.register_service(info, allow_name_change=False)
        self._info = info
        logger.info("LAN server: %s at http://%s:%s/", self.name, address, self.port)

    def _watch(self) -> None:
        previous = None
        try:
            while not self._stop.is_set():
                address = local_address()
                if address != previous or (address is not None and self._client is None):
                    try:
                        self._withdraw()
                        if address is not None:
                            self._publish(address)
                        previous = address
                    except Exception:
                        logger.warning("LAN広告に失敗しました。ネットワーク・名前の競合・UDP 5353を確認してください。")
                        self._withdraw()
                self._stop.wait(3)
        finally:
            self._withdraw()

    def close(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join()
