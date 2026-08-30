from __future__ import annotations

import json
import os
import pickle
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from groq import Groq
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

try:
    import streamlit as st
except ImportError:
    st = None

BASE_DIR = Path(__file__).resolve().parent
ARTIFACTS_DIR = BASE_DIR / "artifacts"

ARABIC_STOPWORDS = set(
    """
    من في على إلى عن مع هذا هذه ذلك التي الذي الذين اللذين اللتين و أو ثم كل بعض
    لا لم لن ما إن أن كان تكون يكون هو هي هم هن أنت أنتم أنتن انا نحن قد لقد
    كما حيث بين عند دون بعد قبل غير سوى إذا لو حتى لكن بل أي كل جميع
    """.split()
)

COLLOQUIAL_TO_LEGAL = {
    "هيسجني": "عقوبة الحبس السجن",
    "هاخد كام سنة": "مدة العقوبة",
    "علقة": "الضرب الإيذاء",
    "ضربت حد": "جريمة الضرب الإيذاء",
    "سرقت": "جريمة السرقة",
    "نصبت على حد": "جريمة النصب والاحتيال",
    "خدعت حد": "جريمة النصب والاحتيال",
    "قتلت": "جريمة القتل",
    "هددت حد": "جريمة التهديد",
    "شتمت حد": "جريمة السب والقذف",
    "زورت ورقة": "جريمة التزوير",
    "هكرت": "الدخول غير المشروع لنظام معلوماتي",
    "فتحت حساب حد": "الدخول غير المشروع إلى حساب إلكتروني",
    "نشرت فيديو حد": "انتهاك حرمة الحياة الخاصة",
    "ابتزاز": "التهديد الإلكتروني والابتزاز",
    "فصلوني من الشغل": "إنهاء عقد العمل والفصل التعسفي",
    "مديري مبيديش حقوقي": "حقوق العامل والأجر",
    "إجازتي": "الإجازات السنوية",
    "مكافأة نهاية الخدمة": "مستحقات نهاية الخدمة",
    "ساعات شغلي كتير": "ساعات العمل والحد الأقصى",
    "شغلت ولد صغير": "تشغيل الأطفال وعمالة الأطفال",
    "ضربت ابني": "حماية الطفل من الإيذاء",
    "فلوس مش نظيفة": "غسل الأموال",
    "سواقة من غير رخصة": "القيادة بدون ترخيص",
    "حادثة عربية": "حوادث المرور والمسؤولية",
    "اتقبضوا عليا": "القبض والحبس الاحتياطي",
    "اتحبست": "الحبس الاحتياطي",
    "رفعت قضية": "تقديم الشكوى والدعوى الجنائية",
}

LEGAL_SYSTEM_PROMPT = """أنت مساعد قانوني مصري متخصص.
أجب حصريًا من النصوص القانونية المرفقة، ولا تضف قواعد قانونية من معرفتك العامة.

قواعد التنسيق والإجابة الأساسية:
1. يمنع تمامًا استخدام الجداول (Markdown Tables) في الإجابة.
2. صغ الإجابة على شكل فقرات قصيرة ونقاط مصفوفة منسقة (Bullet Points أو Numbered Lists) لسهولة القراءة.
3. اذكر اسم القانون ورقمه وسنته ورقم المادة بوضوح بجانب كل نقطة أو فقرة تستند إليها.
4. إذا لم تكفِ النصوص للإجابة، قل ذلك بوضوح ولا تخمّن.
5. اشرح بالعربية الواضحة وبأسلوب منظم ومباشر.
6. لا تدّعِ أن الإجابة بديل عن المحامي أو عن مراجعة أحدث نسخة رسمية من القانون.
7. اختم بهذه العبارة: "هذه معلومة قانونية عامة وليست استشارة قانونية رسمية، ويُرجى الرجوع إلى محامٍ في الحالات الجادة."
"""

def _secret(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value:
        return value
    if st is not None:
        try:
            value = st.secrets.get(name)
            if value:
                return str(value)
        except Exception:
            pass
    return default

def tokenize_ar(text: str) -> list[str]:
    tokens = re.findall(r"[\u0600-\u06FFa-zA-Z0-9]+", str(text).lower())
    return [token for token in tokens if token not in ARABIC_STOPWORDS and len(token) > 1]

def expand_query(query: str) -> str:
    additions = [legal for colloquial, legal in COLLOQUIAL_TO_LEGAL.items() if colloquial in query]
    return f"{query} {' '.join(additions)}".strip() if additions else query

def min_max_normalize(scores: np.ndarray) -> np.ndarray:
    scores = np.asarray(scores, dtype=np.float32)
    low = float(scores.min())
    high = float(scores.max())
    if high == low:
        return np.zeros_like(scores)
    return (scores - low) / (high - low)

def _load_resources_impl() -> dict[str, Any]:
    required = [
        ARTIFACTS_DIR / "chunks_df.parquet",
        ARTIFACTS_DIR / "chunk_embeddings.npy",
        ARTIFACTS_DIR / "bm25_tokenized_corpus.pkl",
        ARTIFACTS_DIR / "metadata.json",
    ]
    missing = [path.name for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError("ملفات Artifacts ناقصة: " + ", ".join(missing))

    metadata = json.loads((ARTIFACTS_DIR / "metadata.json").read_text(encoding="utf-8"))
    chunks_df = pd.read_parquet(ARTIFACTS_DIR / "chunks_df.parquet")
    chunk_embeddings = np.load(ARTIFACTS_DIR / "chunk_embeddings.npy")

    with open(ARTIFACTS_DIR / "bm25_tokenized_corpus.pkl", "rb") as file:
        tokenized_corpus = pickle.load(file)

    if len(chunks_df) != len(chunk_embeddings) or len(chunks_df) != len(tokenized_corpus):
        raise ValueError(
            "عدم تطابق عدد المقاطع: "
            f"chunks={len(chunks_df)}, embeddings={len(chunk_embeddings)}, bm25={len(tokenized_corpus)}"
        )

    expected_dim = int(metadata.get("embedding_dimension", chunk_embeddings.shape[1]))
    if chunk_embeddings.ndim != 2 or chunk_embeddings.shape[1] != expected_dim:
        raise ValueError("أبعاد Embeddings لا تطابق metadata.json")

    model_name = _secret("EMBEDDING_MODEL", metadata["embedding_model"])
    embedding_model = SentenceTransformer(model_name, device="cpu")
    bm25 = BM25Okapi(tokenized_corpus)

    return {
        "chunks_df": chunks_df,
        "chunk_embeddings": chunk_embeddings.astype(np.float32, copy=False),
        "bm25": bm25,
        "embedding_model": embedding_model,
        "metadata": metadata,
    }

if st is not None:
    load_resources = st.cache_resource(show_spinner=False)(_load_resources_impl)
else:
    load_resources = lru_cache(maxsize=1)(_load_resources_impl)

def retrieve_hybrid(query: str, *, alpha: float = 0.62, k: int = 24) -> pd.DataFrame:
    resources = load_resources()
    chunks_df = resources["chunks_df"]
    embeddings = resources["chunk_embeddings"]
    bm25 = resources["bm25"]
    model = resources["embedding_model"]
    metadata = resources["metadata"]

    expanded = expand_query(query.strip())
    bm25_scores = np.asarray(bm25.get_scores(tokenize_ar(expanded)), dtype=np.float32)

    query_prefix = metadata.get("query_prefix", "query: ")
    query_embedding = model.encode(
        [query_prefix + expanded],
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )[0].astype(np.float32, copy=False)

    semantic_scores = embeddings @ query_embedding
    hybrid_scores = (
        alpha * min_max_normalize(semantic_scores)
        + (1 - alpha) * min_max_normalize(bm25_scores)
    )

    k = max(1, min(int(k), len(hybrid_scores)))
    candidate_indices = np.argpartition(hybrid_scores, -k)[-k:]
    sorted_indices = candidate_indices[np.argsort(hybrid_scores[candidate_indices])[::-1]]

    results = chunks_df.iloc[sorted_indices].copy()
    results["score"] = hybrid_scores[sorted_indices]
    results["semantic_score"] = semantic_scores[sorted_indices]
    results["bm25_score"] = bm25_scores[sorted_indices]
    return results.reset_index(drop=True)

def build_context_package(
    query: str,
    *,
    top_n: int = 6,
    pool_k: int = 30,
    word_budget: int = 1100,
    alpha: float = 0.62,
) -> dict[str, Any]:
    candidates = retrieve_hybrid(query, alpha=alpha, k=pool_k)
    selected: list[dict[str, Any]] = []
    seen_articles: set[tuple[str, str]] = set()
    used_words = 0

    for row in candidates.to_dict(orient="records"):
        article_no = str(row.get("article_no", ""))
        key = (str(row.get("law_id", "")), article_no)
        if key in seen_articles:
            continue

        text = str(row.get("chunk_text", "")).strip()
        if not text:
            continue

        words = len(text.split())
        if selected and used_words + words > word_budget:
            continue

        seen_articles.add(key)
        selected.append(row)
        used_words += words
        if len(selected) >= top_n:
            break

    context_blocks = []
    sources = []
    for index, row in enumerate(selected, start=1):
        label = (
            f"المصدر {index}: المادة {row['article_no']} من {row['law_name']} "
            f"رقم {row['law_number']} لسنة {row['law_year']}"
        )
        context_blocks.append(f"[{label}]\n{row['chunk_text']}")
        sources.append(
            {
                "law_id": str(row["law_id"]),
                "law_name": str(row["law_name"]),
                "law_number": str(row["law_number"]),
                "law_year": str(row["law_year"]),
                "article_no": str(row["article_no"]),
                "text": str(row["chunk_text"]),
                "score": float(row["score"]),
            }
        )

    return {
        "query": query,
        "context_text": "\n\n".join(context_blocks),
        "sources": sources,
        "num_sources": len(sources),
        "used_words": used_words,
    }

def build_legal_prompt(query: str, context_text: str) -> str:
    return f"""النصوص القانونية المسترجعة من قاعدة المشروع:
---
{context_text}
---

سؤال المستخدم:
{query}

صِغ الإجابة وفق تعليمات النظام على شكل نقاط واضحة ومحددة بدون استخدام جداول."""

def ask_legal_question(
    query: str,
    *,
    top_n: int = 6,
    word_budget: int = 1100,
    alpha: float = 0.62,
) -> dict[str, Any]:
    query = query.strip()
    if not query:
        raise ValueError("السؤال فارغ")

    package = build_context_package(
        query,
        top_n=top_n,
        word_budget=word_budget,
        alpha=alpha,
    )

    if not package["sources"]:
        return {
            "query": query,
            "answer": "لم أجد نصوصًا قانونية كافية في قاعدة المشروع للإجابة عن هذا السؤال.",
            "sources": [],
            "context_package": package,
        }

    api_key = _secret("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "مفتاح GROQ_API_KEY غير موجود. أضيفيه في Streamlit Secrets أو في متغيرات البيئة."
        )

    model_name = _secret("GROQ_MODEL", "openai/gpt-oss-120b")
    client = Groq(api_key=api_key)

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": LEGAL_SYSTEM_PROMPT},
            {"role": "user", "content": build_legal_prompt(query, package["context_text"])},
        ],
        temperature=0.15,
        max_tokens=1200,
    )

    answer = response.choices[0].message.content or "تعذر تكوين الإجابة."
    return {
        "query": query,
        "answer": answer,
        "sources": package["sources"],
        "context_package": package,
    }

def backend_health() -> dict[str, Any]:
    resources = load_resources()
    return {
        "chunks": len(resources["chunks_df"]),
        "embedding_shape": tuple(resources["chunk_embeddings"].shape),
        "model": resources["metadata"]["embedding_model"],
    }
