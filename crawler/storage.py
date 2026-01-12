import json
from pathlib import Path
from typing import Iterable, Set

def ensure_parent(path: str):
    Path(path).parent.mkdir(parents=True, exist_ok=True)

def append_jsonl(path: str, record: dict):
    ensure_parent(path)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

def load_existing_urls(jsonl_path: str) -> Set[str]:
    p = Path(jsonl_path)
    if not p.exists():
        return set()

    urls = set()
    with p.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                u = obj.get("url")
                if u:
                    urls.add(u)
            except Exception:
                pass
    return urls