"""Run a WSGI app on a background thread so browser tests have a real URL to hit."""

from __future__ import annotations

import logging
import threading

from werkzeug.serving import make_server


class LiveServer:
    def __init__(self, app, host: str = "127.0.0.1", port: int = 0) -> None:
        logging.getLogger("werkzeug").setLevel(logging.ERROR)  # keep test output readable
        self._server = make_server(host, port, app, threaded=True)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self.host = host

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self._server.server_port}"

    def start(self) -> LiveServer:
        self._thread.start()
        return self

    def stop(self) -> None:
        self._server.shutdown()
        self._thread.join(timeout=5)

    def __enter__(self) -> LiveServer:  # noqa: PYI034 - Self needs Python 3.11, we support 3.10
        return self.start()

    def __exit__(self, *exc: object) -> None:
        self.stop()
