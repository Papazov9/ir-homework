import json
import re
from pathlib import Path

def guess_language_from_name(filename: str) -> str:
    name = filename.upper()

    m = re.match(r"^(BG|RU|EN|IT|FR|DE|ES|PL|CS|UK|TR|AR|ZH|HI|EL)_\d+", name)
    if m:
        return m.group(1).lower()

    m = re.search(r"_(BG|RU|EN|IT|FR|DE|ES|PL|CS|UK|TR|AR|ZH|HI|EL)_", name)
    if m:
        return m.group(1).lower()

    return "unknown"

def clean_text(text: str) -> str:
    text = text.replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text

def load_txt_folder_to_jsonl(input_dir: str, output_jsonl: str):
    in_dir = Path(input_dir)
    out_path = Path(output_jsonl)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    records = []
    for p in sorted(in_dir.glob("*.txt")):
        raw = p.read_text(encoding="utf-8", errors="ignore")
        text = clean_text(raw)
        doc_id = p.stem
        lang = guess_language_from_name(p.name)

        records.append({
            "id": f"semeval_{doc_id}",
            "source": "semeval",
            "lang": lang,
            "title": doc_id,
            "text": text,
        })

    with out_path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"Saved {len(records)} SemEval docs to {out_path}")

if __name__ == "__main__":
    load_txt_folder_to_jsonl("data/semeval_raw_txt", "data/semeval.jsonl")