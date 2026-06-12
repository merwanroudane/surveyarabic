# -*- coding: utf-8 -*-
"""
Open-ended (qualitative) answer analysis: cleaning, keyword extraction,
lexicon-based Arabic sentiment, representative quotes and an automatic
Arabic summary paragraph.  An optional ``llm_callable`` hook lets the user
plug in any large-language-model function for deeper thematic analysis.
"""

from collections import Counter

import pandas as pd

from .textutils import (ARABIC_STOPWORDS, NEGATION_WORDS, NEGATIVE_LEXICON,
                        POSITIVE_LEXICON, WEAK_ANSWERS, normalize_ar, tokenize)


def clean_answers(series):
    """Drop missing / weak / duplicated answers; return cleaned text Series."""
    s = series.dropna().astype(str).map(str.strip)
    s = s[s != ""]
    norm = s.map(normalize_ar)
    keep = ~norm.isin(WEAK_ANSWERS) & ~norm.duplicated()
    return s[keep]


def keyword_frequencies(series, top_n=20, min_len=3):
    """Most frequent informative tokens -> DataFrame (keyword, count, %)."""
    counter = Counter()
    for text in series.dropna():
        for tok in tokenize(normalize_ar(text)):
            if len(tok) >= min_len and tok not in ARABIC_STOPWORDS and not tok.isdigit():
                counter[tok] += 1
    total = sum(counter.values()) or 1
    rows = [(w, c, round(100 * c / total, 2)) for w, c in counter.most_common(top_n)]
    return pd.DataFrame(rows, columns=["الكلمة المفتاحية", "التكرار", "النسبة %"])


def sentiment_score(text):
    """Lexicon-based polarity in [-1, 1] with simple negation handling."""
    toks = tokenize(normalize_ar(text))
    pos = neg = 0
    for i, tok in enumerate(toks):
        negated = i > 0 and toks[i - 1] in NEGATION_WORDS
        if tok in POSITIVE_LEXICON:
            neg, pos = (neg + 1, pos) if negated else (neg, pos + 1)
        elif tok in NEGATIVE_LEXICON:
            neg, pos = (neg, pos + 1) if negated else (neg + 1, pos)
    total = pos + neg
    return 0.0 if total == 0 else (pos - neg) / total


def sentiment_label(score, neutral_band=0.15):
    if score > neutral_band:
        return "إيجابي"
    if score < -neutral_band:
        return "سلبي"
    return "محايد"


def sentiment_analysis(series):
    """Per-answer sentiment table + distribution summary table."""
    answers = clean_answers(series)
    detail = pd.DataFrame({
        "الإجابة": answers.to_numpy(),
        "درجة المشاعر": [round(sentiment_score(t), 3) for t in answers],
    })
    detail["التصنيف"] = detail["درجة المشاعر"].map(sentiment_label)
    counts = detail["التصنيف"].value_counts()
    summary = pd.DataFrame({
        "التصنيف": counts.index,
        "العدد": counts.to_numpy(),
        "النسبة %": (100 * counts / len(detail)).round(1).to_numpy(),
    }) if len(detail) else pd.DataFrame(columns=["التصنيف", "العدد", "النسبة %"])
    return detail, summary


def representative_quotes(series, n=5):
    """Pick informative quotes: longest cleaned answers with strongest polarity."""
    answers = clean_answers(series)
    if answers.empty:
        return []
    scored = sorted(answers, key=lambda t: (abs(sentiment_score(t)), len(tokenize(t))),
                    reverse=True)
    return scored[:n]


def text_summary_paragraph(column_name, keywords_df, sentiment_summary):
    """Generate an Arabic paragraph summarising the open answers."""
    if keywords_df.empty:
        return f"لم تتوفر إجابات مفتوحة كافية لتحليل السؤال ({column_name})."
    top = "، ".join(keywords_df["الكلمة المفتاحية"].head(5))
    para = (f"أظهر تحليل الإجابات المفتوحة للسؤال ({column_name}) أن أكثر "
            f"الكلمات المفتاحية تكراراً هي: {top}. ")
    if not sentiment_summary.empty:
        dist = {r["التصنيف"]: r["النسبة %"] for _, r in sentiment_summary.iterrows()}
        dom = sentiment_summary.iloc[0]["التصنيف"]
        para += ("كما أشار تحليل المشاعر إلى أن الاتجاه العام للإجابات "
                 f"يميل إلى الطابع ({dom})، بواقع "
                 + "، و".join(f"{v}% إجابات {k}ة" if k != "محايد" else f"{v}% إجابات محايدة"
                              for k, v in dist.items()) + ".")
    return para


def analyze_open_text(df, text_cols, top_n=20, llm_callable=None):
    """Full open-text pipeline for each column in ``text_cols``.

    Returns ``{column: {keywords, sentiment_detail, sentiment_summary,
    quotes, paragraph, llm_analysis}}``.  ``llm_callable`` (optional) is any
    function ``f(prompt: str) -> str`` -- e.g. a wrapper around a local or
    remote LLM -- used to produce a deeper thematic analysis.
    """
    results = {}
    for col in text_cols:
        if col not in df.columns:
            continue
        kw = keyword_frequencies(df[col], top_n=top_n)
        detail, summary = sentiment_analysis(df[col])
        quotes = representative_quotes(df[col])
        para = text_summary_paragraph(col, kw, summary)
        llm_out = None
        if llm_callable is not None:
            answers = clean_answers(df[col])
            prompt = ("حلل الإجابات المفتوحة التالية تحليلاً موضوعياً، واستخرج "
                      "أبرز المواضيع والتوصيات في فقرة عربية أكاديمية:\n\n"
                      + "\n".join(f"- {a}" for a in answers.head(100)))
            try:
                llm_out = llm_callable(prompt)
            except Exception as exc:  # LLM failures must not break the pipeline
                llm_out = f"تعذر تنفيذ تحليل الذكاء الاصطناعي: {exc}"
        results[col] = {
            "keywords": kw, "sentiment_detail": detail,
            "sentiment_summary": summary, "quotes": quotes,
            "paragraph": para, "llm_analysis": llm_out,
        }
    return results
