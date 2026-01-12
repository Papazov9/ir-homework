import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from crawler.core import clean_text, stable_id
from crawler.sources.base import Article, SourceAdapter


class SegaAdapter(SourceAdapter):
    name = "sega"
    lang = "bg"
    base = "https://www.segabg.com"

    def __init__(self):
        self.seeds = [
            f"{self.base}/hot-news",
            f"{self.base}/category-bulgaria",
            f"{self.base}/category-economy",
            f"{self.base}/category-culture",
            f"{self.base}/category-sport",
            f"{self.base}/category-video",
        ]
        self.article_re = re.compile(r"^/(?:hot/)?category-[^/]+/[^/]+$")

        self.stop_markers = (
            "Ключови думи",
            "Още новини по темата",
            "ОЩЕ НОВИНИ",
            "Още по темата",
        )
        self.drop_contains = (
            'Новините на "Сега"',
            "Запиши се",
            "Последвайте ни",
            "можете да направите дарение",
            "дарение през PayPal",
            "Всички права запазени",
        )

    def discover(self, client, limit: int) -> list[str]:
        urls = []
        for seed in self.seeds:
            r = client.get(seed)
            if not r or r.status_code != 200:
                continue

            soup = BeautifulSoup(r.text, "lxml")
            for a in soup.select("a[href]"):
                href = (a.get("href") or "").strip()
                if not href:
                    continue

                u = urljoin(seed, href)
                p = urlparse(u)

                if p.netloc and "segabg.com" not in p.netloc:
                    continue

                path = p.path.rstrip("/")
                if self.article_re.match(path):
                    urls.append(u)

        seen, out = set(), []
        for u in urls:
            if u not in seen:
                seen.add(u)
                out.append(u)
            if len(out) >= limit:
                break
        return out

    def parse(self, client, url: str):
        r = client.get(url)
        if not r or r.status_code != 200:
            return None

        soup = BeautifulSoup(r.text, "lxml")

        container = soup.find("article") or soup.find("main") or soup

        h1 = None
        if container and hasattr(container, "find"):
            h1 = container.find("h1")
        if not h1:
            h1 = soup.find("h1")
        if not h1:
            return None

        title = clean_text(h1.get_text(" "))

        page_text = clean_text(container.get_text("\n"))
        date = ""
        m = re.search(r"\b\d{1,2}\s+[А-Яа-я]+\.?\s+\d{4}\b", page_text)
        if m:
            date = m.group(0)

        strings = [clean_text(s) for s in container.stripped_strings]
        strings = [s for s in strings if s]

        started = False
        kept = []
        for s in strings:
            if not started:
                if s == title or (title and title in s):
                    started = True
                continue

            if any(sm in s for sm in self.stop_markers):
                break

            if any(bad in s for bad in self.drop_contains):
                continue

            if "директно във вашия мейл" in s:
                continue

            if len(s) < 25:
                continue

            kept.append(s)

        text = clean_text(" ".join(kept))

        idx = text.find("Ако искате да подкрепите")
        if idx != -1 and idx > 100:
            text = text[:idx].strip()

        if len(text) < 160:
            return None

        return Article(
            id=stable_id(self.name, url),
            source=self.name,
            url=url,
            title=title or url,
            date=date,
            lang=self.lang,
            text=text,
        )