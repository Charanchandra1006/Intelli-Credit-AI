"""WebSocket tunnel for NeonDB serverless PostgreSQL on port 443.

When outbound TCP port 5432 is blocked by a firewall or ISP, NeonDB exposes its
PostgreSQL wire proxy over TLS WebSockets at ``wss://<host>/v2``. This bridge
listens on ``127.0.0.1`` and relays raw PostgreSQL wire bytes for each psycopg
connection over WebSocket port 443.
"""
import socket
import threading
import time
from typing import Dict, Optional

import websockets.sync.client as ws_client

from utils.logger import get_logger

logger = get_logger(__name__)


def can_reach_tcp(host: str, port: int = 5432, timeout: float = 1.5) -> bool:
    """Return True if a direct TCP connection to host:port succeeds quickly."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


class NeonWebSocketBridge:
    """Localhost TCP-to-WSS bridge targeting ``wss://<host>/v2``."""

    def __init__(self, target_host: str) -> None:
        self.target_host = target_host
        self._ws_url = f"wss://{target_host}/v2"
        self._server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server.bind(("127.0.0.1", 0))
        self._server.listen(16)
        self.port: int = self._server.getsockname()[1]
        self._stopped = False
        self._accept_thread = threading.Thread(
            target=self._accept_loop,
            name=f"neon-ws-bridge-{self.port}",
            daemon=True,
        )
        self._accept_thread.start()
        logger.info(
            "Started NeonDB WebSocket bridge on 127.0.0.1:%d -> %s",
            self.port,
            self._ws_url,
        )

    def _accept_loop(self) -> None:
        while not self._stopped:
            try:
                client_sock, _ = self._server.accept()
            except OSError:
                break
            threading.Thread(
                target=self._relay_connection,
                args=(client_sock,),
                daemon=True,
            ).start()

    def _relay_connection(self, client_sock: socket.socket) -> None:
        ws_conn = None
        last_exc = None
        for attempt, delay in enumerate((0.5, 1.5, 0.0), start=1):
            try:
                ws_conn = ws_client.connect(self._ws_url, open_timeout=10, max_size=None)
                break
            except Exception as exc:
                last_exc = exc
                if attempt < 3:
                    logger.warning(
                        "NeonDB WebSocket connect attempt %d/3 failed (%s): %s — retrying...",
                        attempt,
                        self._ws_url,
                        exc,
                    )
                    time.sleep(delay)
        if ws_conn is None:
            logger.warning("NeonDB WebSocket connect failed (%s): %s", self._ws_url, last_exc)
            try:
                client_sock.close()
            except OSError:
                pass
            return

        def tcp_to_ws() -> None:
            try:
                while True:
                    chunk = client_sock.recv(65536)
                    if not chunk:
                        break
                    ws_conn.send(chunk)
            except Exception:
                pass
            finally:
                try:
                    ws_conn.close()
                except Exception:
                    pass

        def ws_to_tcp() -> None:
            try:
                for message in ws_conn:
                    payload = message if isinstance(message, (bytes, bytearray)) else message.encode()
                    client_sock.sendall(payload)
            except Exception:
                pass
            finally:
                try:
                    client_sock.close()
                except OSError:
                    pass

        t_up = threading.Thread(target=tcp_to_ws, daemon=True)
        t_down = threading.Thread(target=ws_to_tcp, daemon=True)
        t_up.start()
        t_down.start()
        t_up.join()
        t_down.join()

    def close(self) -> None:
        self._stopped = True
        try:
            self._server.close()
        except OSError:
            pass


_bridge_lock = threading.Lock()
_bridges: Dict[str, NeonWebSocketBridge] = {}
_direct_reachability: Dict[str, bool] = {}


def get_or_start_bridge(host: str, port: int = 5432) -> Optional[NeonWebSocketBridge]:
    """Return a local Neon WebSocket bridge if direct TCP 5432 is blocked."""
    if not host or "neon.tech" not in host:
        return None
    cache_key = f"{host}:{port}"
    with _bridge_lock:
        reachable = _direct_reachability.get(cache_key)
        if reachable is None:
            reachable = can_reach_tcp(host, port)
            _direct_reachability[cache_key] = reachable
            if not reachable:
                logger.warning(
                    "Direct TCP %s:%d is unreachable; routing NeonDB over HTTPS WebSocket port 443.",
                    host,
                    port,
                )
        if reachable:
            return None
        bridge = _bridges.get(host)
        if bridge is None:
            bridge = NeonWebSocketBridge(host)
            _bridges[host] = bridge
        return bridge
