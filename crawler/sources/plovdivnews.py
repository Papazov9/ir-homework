from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

from crawler.core import clean_text, stable_id
from crawler.sources.base import Article, SourceAdapter


class PlovdivNewsAdapter(SourceAdapter):
    name = "plovdivnews"
    lang = "bg"
    base = "https://plovdivnews.bg"

    def __init__(self):
        self.seeds = [
            f"{self.base}/",
            f"{self.base}/world",
            f"{self.base}/politika",
            f"{self.base}/sport",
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
                p = urlparse(full)

                if p.netloc and "plovdivnews.bg" not in p.netloc:
                    continue

                if "/item/" in p.path:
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
        t = soup.find("time")
        if t:
            date = clean_text(t.get("datetime") or t.get_text(" "))

        text = ""
        article = soup.find("article")
        if article:
            ps = article.select("p")
            text = clean_text(" ".join(p.get_text(" ", strip=True) for p in ps))

        if len(text) < 250:
            for sel in [".itemFullText", ".itemBody", ".content", ".article-content", "main"]:
                node = soup.select_one(sel)
                if node:
                    ps = node.select("p")
                    text = clean_text(" ".join(p.get_text(" ", strip=True) for p in ps))
                    if len(text) >= 250:
                        break

        if len(text) < 250:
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