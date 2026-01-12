from crawler.core import HttpClient, polite_sleep
from crawler.sources.plovdivnews import PlovdivNewsAdapter
from crawler.sources.sega import SegaAdapter
from crawler.storage import append_jsonl, load_existing_urls
from crawler.sources.bnr import BnrAdapter
from crawler.sources.bgonair import BgonairAdapter
from crawler.sources.trud import TrudAdapter
from crawler.sources.investor import InvestorAdapter
from crawler.sources.dnesplus import DnesPlusAdapter

OUTPUT = "data/articles.jsonl"

def crawl_sources(per_source_discovery_limit=40, sleep_s=1.0):
    client = HttpClient(timeout_s=20)
    seen_urls = load_existing_urls(OUTPUT)

    adapters = [
        BnrAdapter(),
        BgonairAdapter(),
        TrudAdapter(),
        InvestorAdapter(),
        PlovdivNewsAdapter(),
        SegaAdapter(),
        DnesPlusAdapter()
    ]

    saved = 0

    for ad in adapters:
        print(f"\n=== Crawling source: {ad.name} ===")
        urls = ad.discover(client, limit=per_source_discovery_limit)
        print(f"Discovered {len(urls)} URLs")

        for url in urls:
            if url in seen_urls:
                continue

            try:
                article = ad.parse(client, url)
                if article is None:
                    print(f"[SKIP] parse failed: {url}")
                else:
                    append_jsonl(OUTPUT, article.__dict__)
                    seen_urls.add(url)
                    saved += 1
                    print(f"[OK] {ad.name} {saved}: {article.title[:80]}")
            except Exception as e:
                print(f"[ERR] {ad.name}: {url} -> {e}")

            polite_sleep(sleep_s)

    print(f"\nDone. Saved {saved} new articles to {OUTPUT}")

if __name__ == "__main__":
    crawl_sources(per_source_discovery_limit=300, sleep_s=1.0)