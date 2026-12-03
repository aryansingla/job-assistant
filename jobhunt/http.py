from __future__ import annotations

import os
import time
from typing import Optional

import requests


class Http:
    def __init__(self, delay: Optional[float] = None, timeout: float = 25.0):
        self.delay = float(os.environ.get("HTTP_DELAY", delay if delay is not None else 0.15))
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "JobHuntBot/0.1 (+personal job search; contact aryansingla1101@gmail.com)",
                "Accept": "application/json, text/html;q=0.9,*/*;q=0.8",
            }
        )
        self._last = 0.0

    def _throttle(self) -> None:
        now = time.monotonic()
        wait = self.delay - (now - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.monotonic()

    def get(self, url: str, **kwargs) -> requests.Response:
        self._throttle()
        kwargs.setdefault("timeout", self.timeout)
        return self.session.get(url, **kwargs)

    def post(self, url: str, **kwargs) -> requests.Response:
        self._throttle()
        kwargs.setdefault("timeout", self.timeout)
        return self.session.post(url, **kwargs)
