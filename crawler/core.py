import hashlib
import re
import time
from dataclasses import dataclass
from typing import Optional

import requests

DEFAULT_HEADERS = {
    "User-Agent": "mini-course-project/1.0 (student crawler; polite; no auth)"
}

def stable_id(source: str, url: str) -> str:
    h = hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]
    return f"{source}_{h}"

def clean_text(s: str) -> str:
    s = s.replace("\u00a0", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s

@dataclass
class FetchResult:
    url: str
    status_code: int
    text: str

class HttpClient:
    def __init__(self, timeout_s: int = 20):
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)
        self.timeout_s = timeout_s

    def get(self, url: str) -> FetchResult:
        r = self.session.get(url, timeout=self.timeout_s)
        r.raise_for_status()
        return FetchResult(url=url, status_code=r.status_code, text=r.text)

def polite_sleep(seconds: float):
    if seconds > 0:
        time.sleep(seconds)
