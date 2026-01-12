import json
from pathlib import Path
import numpy as np

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def read_jsonl(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def snippet(text: str, n: int):
    return text[:n] + "…" if len(text) > n else text

def load_stopwords(path: str) -> set[str]:
    with open(path, "r", encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip() and not line.startswith("#")}


def top_contributing_terms(vectorizer, q_vec, d_vec, top_n=8):
    contrib = q_vec.multiply(d_vec)
    if contrib.nnz == 0:
        return []
    idx = contrib.indices
    data = contrib.data
    names = vectorizer.get_feature_names_out()
    top = np.argsort(data)[-top_n:][::-1]
    return [names[idx[i]] for i in top]


def search_by_semeval_id(
    semeval_jsonl: str,
    articles_jsonl: str,
    semeval_id: str,
    top_k: int = 10,
):
    semeval_docs = read_jsonl(semeval_jsonl)
    articles = read_jsonl(articles_jsonl)
    articles = [a for a in articles if a.get("lang") == "bg"]

    query = next((d for d in semeval_docs if d["id"] == semeval_id), None)
    if not query:
        raise ValueError(f"SemEval ID not found: {semeval_id}")

    corpus_texts = [a["text"] for a in articles]

    stopwords = list(load_stopwords("ir/bg_stopwords.txt"))
    
    vectorizer = TfidfVectorizer(
    lowercase=True,
    ngram_range=(1, 2),
    min_df=2,
    max_df=0.90,
    stop_words=stopwords,
    token_pattern=r"(?u)\b[а-яa-z]{3,}\b",
    )

    doc_matrix = vectorizer.fit_transform(corpus_texts)
    q_vec = vectorizer.transform([query["text"]])

    sims = cosine_similarity(q_vec, doc_matrix).ravel()
    best = sims.argsort()[-top_k:][::-1]

    results = []
    for i in best:
        art = articles[i]
        overlap = top_contributing_terms(
            vectorizer, q_vec, doc_matrix[i], top_n=8
        )

        results.append({
            "score": float(sims[i]),
            "title": art.get("title", ""),
            "source": art.get("source", ""),
            "url": art.get("url", ""),
            "snippet": snippet(art["text"], 260),
            "overlap_terms": overlap,
        })

    return {
        "query": {
            "id": query["id"],
            "snippet": snippet(query["text"], 420),
        },
        "results": results,
    }


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--semeval", default="data/semeval.jsonl")
    ap.add_argument("--articles", default="data/articles.jsonl")
    ap.add_argument("--semeval_id", required=True)
    ap.add_argument("--top_k", type=int, default=5)
    args = ap.parse_args()

    out = search_by_semeval_id(
        args.semeval,
        args.articles,
        semeval_id=args.semeval_id,
        top_k=args.top_k,
    )

    print("\n=== QUERY (SemEval) ===")
    print(out["query"]["snippet"])

    print("\n=== RESULTS ===")
    for r in out["results"]:
        print(f"\n[{r['score']:.3f}] {r['source']} – {r['title']}")
        print("Overlap:", ", ".join(r["overlap_terms"]))
        print(r["snippet"])