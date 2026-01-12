import json
from pathlib import Path
import numpy as np
import streamlit as st
import subprocess
import time

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def read_jsonl(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def snippet(text: str, n: int):
    return text[:n] + "…" if len(text) > n else text


def load_stopwords(path: str) -> list[str]:
    p = Path(path)
    if not p.exists():
        return []
    with open(p, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip() and not line.startswith("#")]


def top_contributing_terms(vectorizer, q_vec, d_vec, top_n=10):
    contrib = q_vec.multiply(d_vec)
    if contrib.nnz == 0:
        return []
    idx = contrib.indices
    data = contrib.data
    names = vectorizer.get_feature_names_out()
    top = np.argsort(data)[-top_n:][::-1]
    return [names[idx[i]] for i in top]


@st.cache_data
def load_semeval(semeval_jsonl: str):
    docs = read_jsonl(semeval_jsonl)
    return [d for d in docs if d.get("lang") == "bg"]


@st.cache_data
def load_articles(articles_jsonl: str):
    arts = read_jsonl(articles_jsonl)
    return [a for a in arts if a.get("lang") == "bg"]


@st.cache_resource
def build_index(articles, stopwords):
    corpus_texts = [a["text"] for a in articles]
    vectorizer = TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.90,
        stop_words=stopwords,
        token_pattern=r"(?u)\b[а-яa-z]{3,}\b",
    )
    doc_matrix = vectorizer.fit_transform(corpus_texts)
    return vectorizer, doc_matrix

def read_jsonl_ids(path: str) -> set[str]:
    p = Path(path)
    if not p.exists():
        return set()
    ids = set()
    with open(p, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if "id" in obj:
                    ids.add(obj["id"])
            except Exception:
                continue
    return ids


def read_jsonl_map_by_id(path: str) -> dict[str, dict]:
    p = Path(path)
    if not p.exists():
        return {}
    out = {}
    with open(p, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if "id" in obj:
                    out[obj["id"]] = obj
            except Exception:
                continue
    return out


def run_crawler():
    proc = subprocess.run(
        ["python", "-m", "crawler.run_crawl"],
        capture_output=True,
        text=True,
    )
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    return proc.returncode, out


def search(query_text: str, articles, vectorizer, doc_matrix, top_k: int):
    q_vec = vectorizer.transform([query_text])
    sims = cosine_similarity(q_vec, doc_matrix).ravel()
    best = sims.argsort()[-top_k:][::-1]

    results = []
    for i in best:
        art = articles[i]
        overlap = top_contributing_terms(vectorizer, q_vec, doc_matrix[i], top_n=10)
        results.append({
            "score": float(sims[i]),
            "title": art.get("title", "") or "(без заглавие)",
            "source": art.get("source", ""),
            "url": art.get("url", ""),
            "snippet": snippet(art.get("text", ""), 500),
            "overlap_terms": overlap,
        })
    return results


def highlight_terms(text: str, terms: list[str]) -> str:
    if not terms:
        return text
    out = text
    for t in sorted(set(terms), key=len, reverse=True):
        if len(t) < 3:
            continue
        out = out.replace(t, f"<mark>{t}</mark>")
    return out


st.set_page_config(page_title="IR mini-course-project", layout="wide")

st.title("SemEval → Търсене в crawled новини (TF-IDF)")
st.caption("Избираш SemEval документ, системата намира най-близките новини от crawled сайтовете и показва припокриващи ключови думи.")

with st.sidebar:
    st.header("Настройки")
    semeval_path = st.text_input("SemEval JSONL", value="data/semeval.jsonl")
    articles_path = st.text_input("Articles JSONL", value="data/articles.jsonl")
    top_k = st.slider("Top K", 3, 30, 5)
    stopwords_path = st.text_input("Stopwords", value="ir/bg_stopwords.txt")
    st.divider()
    use_manual = st.toggle("Ръчно query", value=False)

    if "manual_text" not in st.session_state:
        st.session_state.manual_text = ""

    manual_text = st.session_state.manual_text

    if use_manual:
        st.session_state.manual_text = st.text_area(
        "Query текст",
        value=st.session_state.manual_text,
        height=220,
        placeholder="Постави/напиши текст за търсене…"
        )
        manual_text = st.session_state.manual_text

        if st.button("Използвай текущия SemEval текст като начало"):
            st.session_state["prefill_manual_from_semeval"] = True
    st.divider()
    st.subheader("Crawl")
    crawl_now = st.button("Crawl now (добави нови статии)")
    show_crawl_log = st.toggle("Покажи crawl log", value=False)
    st.divider()
    if st.button("Refresh data (презареди SemEval + статии)"):
        st.cache_data.clear()
        st.cache_resource.clear()
        st.rerun()


stopwords = load_stopwords(stopwords_path)
semeval_docs = load_semeval(semeval_path)
articles = load_articles(articles_path)

st.success(f"Заредени: {len(semeval_docs)} SemEval BG документа и {len(articles)} crawled BG статии.")

options = []
doc_by_label = {}
for d in semeval_docs:
    sid = d["id"]
    txt = (d.get("text") or "").replace("\n", " ").strip()
    label = f"{sid} — {snippet(txt, 80)}"
    options.append(label)
    doc_by_label[label] = d

selected = st.selectbox("Избери SemEval документ", options)
doc = doc_by_label[selected]

if st.session_state.get("prefill_manual_from_semeval"):
    st.session_state.manual_text = (doc.get("text") or "").strip()
    st.session_state["prefill_manual_from_semeval"] = False
    st.rerun()


vectorizer, doc_matrix = build_index(articles, stopwords)

run = st.button("Търси", type="primary")

ARTICLES_PATH = articles_path

if crawl_now:
    st.info("Стартирам crawler-а…")

    before_map = read_jsonl_map_by_id(ARTICLES_PATH)
    before_ids = set(before_map.keys())

    t0 = time.time()
    code, crawl_log = run_crawler()
    t1 = time.time()

    after_map = read_jsonl_map_by_id(ARTICLES_PATH)
    after_ids = set(after_map.keys())

    new_ids = list(after_ids - before_ids)
    new_articles = [after_map[i] for i in new_ids if i in after_map]

    st.success(f"Crawl приключи за {t1 - t0:.1f}s. Нови статии: {len(new_articles)}")

    if new_articles:
        def sort_key(a):
            return (a.get("date") or a.get("published_at") or "", a.get("source") or "", a.get("title") or "")

        new_articles_sorted = sorted(new_articles, key=sort_key, reverse=True)[:50]

        st.subheader("🆕 Ново-добавени статии (последните 50)")
        for a in new_articles_sorted:
            with st.container(border=True):
                st.markdown(f"**{a.get('source','')} — {a.get('title','(без заглавие)')}**")
                if a.get("url"):
                    st.markdown(a["url"])
                d = a.get("date") or a.get("published_at") or ""
                if d:
                    st.caption(d)
                st.write(snippet(a.get("text",""), 280))

    if show_crawl_log:
        st.subheader("Crawl log")
        st.code(crawl_log[:15000])

    st.cache_data.clear()
    st.cache_resource.clear()
    st.rerun()


if run:
    doc = doc_by_label[selected]

    if use_manual:
        query_text = (st.session_state.manual_text or "").strip()
        if not query_text:
            st.warning("Моля, въведи текст в 'Ръчно query', за да търсиш.")
            st.stop()
        st.info("🔎 Търсене по: **Ръчно query**")
    else:
        query_text = (doc.get("text") or "").strip()
        st.info(f"🔎 Търсене по: **SemEval документ** ({doc.get('id','')})")

    results = search(query_text, articles, vectorizer, doc_matrix, top_k=top_k)

    left, right = st.columns([1, 1])

    with left:
        st.subheader("SemEval snippet")
        all_terms = []
        for r in results:
            all_terms.extend(r["overlap_terms"])
        st.markdown(highlight_terms(snippet(query_text, 1200), all_terms[:20]), unsafe_allow_html=True)

    with right:
        st.subheader("Top резултати (crawled)")
        for r in results:
            with st.container(border=True):
                st.markdown(f"**[{r['score']:.3f}] {r['source']} — {r['title']}**")
                if r["url"]:
                    st.markdown(r["url"])
                st.caption("Overlap: " + (", ".join(r["overlap_terms"]) if r["overlap_terms"] else "—"))
                st.markdown(highlight_terms(r["snippet"], r["overlap_terms"]), unsafe_allow_html=True)
