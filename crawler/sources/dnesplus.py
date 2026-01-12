from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

from crawler.core import clean_text, stable_id
from crawler.sources.base import Article, SourceAdapter


class DnesPlusAdapter(SourceAdapter):
    name = "dnesplus"
    lang = "bg"
    base = "https://dnesplus.bg"

    def __init__(self):
        self.seeds = [
            f"{self.base}/vsichki-novini",
            f"{self.base}/bulgaria",
            f"{self.base}/es-i-svyat",
            f"{self.base}/nauka",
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

                if p.netloc and "dnesplus.bg" not in p.netloc:
                    continue

                if "_" in p.path and p.path.count("/") >= 2:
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

        candidates = [
            "article",
            ".article-content",
            ".content",
            ".post-content",
            ".entry-content",
            ".news-content",
        ]

        for sel in candidates:
            node = soup.select_one(sel)
            if node:
                ps = node.select("p")
                if ps:
                    text = " ".join(p.get_text(" ", strip=True) for p in ps)
                else:
                    text = node.get_text(" ", strip=True)
                text = clean_text(text)
                if len(text) >= 250:
                    break

        if len(text) < 250:
            ps = soup.select("p")
            text = clean_text(" ".join(p.get_text(" ", strip=True) for p in ps))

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