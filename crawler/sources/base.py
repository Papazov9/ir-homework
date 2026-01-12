from dataclasses import dataclass
from typing import Iterable, Optional

@dataclass
class Article:
    id: str
    source: str
    url: str
    title: str
    date: str
    lang: str
    text: str

class SourceAdapter:
    name: str = "base"
    lang: str = "bg"

    def discover(self, client, limit: int) -> list[str]:
        """Return a list of article URLs."""
        raise NotImplementedError

    def parse(self, client, url: str) -> Optional[Article]:
        """Download and parse an article URL into an Article object."""
        raise NotImplementedError