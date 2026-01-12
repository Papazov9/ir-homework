from bs4 import BeautifulSoup
from urllib.parse import urljoin
from readability import Document

from crawler.core import clean_text, stable_id
from crawler.sources.base import Article, SourceAdapter

class BgonairAdapter(SourceAdapter):
    name = "bgonair"
    lang = "bg"

    def __init__(self):
        self.seeds = [
            "https://www.bgonair.bg/c/193-posledni",
            "https://www.bgonair.bg/c/2-bulgaria",
        ]

    def discover(self, client, limit: int) -> list[str]:
        urls = []
        for seed in self.seeds:
            html = client.get(seed).text
            soup = BeautifulSoup(html, "lxml")
            for a in soup.select("a[href]"):
                href = (a.get("href") or "").strip()
                if not href:
                    continue
                full = urljoin(seed, href)

                # Heuristic: bgonair articles often look like /a/<id>-<slug>
                if "/a/" in full:
                    urls.append(full)

        seen, out = set(), []
        for u in urls:
            if u not in seen:
                seen.add(u)
                out.append(u)
            if len(out) >= limit:
                break
        return out

    def parse(self, client, url: str):
        html = client.get(url).text
        soup = BeautifulSoup(html, "lxml")

        title = ""
        h1 = soup.find("h1")
        if h1:
            title = clean_text(h1.get_text(" "))

        date = ""
        # Many sites store date in meta tags
        meta_time = soup.find("meta", {"property": "article:published_time"})
        if meta_time and meta_time.get("content"):
            date = clean_text(meta_time["content"])

        doc = Document(html)
        content_html = doc.summary()
        content_soup = BeautifulSoup(content_html, "lxml")
        text = clean_text(content_soup.get_text(" "))

        if len(text) < 200:
            return None

        return Article(
            id=stable_id(self.name, url),
            source=self.name,
            url=url,
            title=title,
            date=date,
            lang=self.lang,
            text=text,
        )