import sys
import unicodedata
import faiss
import nltk
import numpy as np
import pandas as pd
from nltk.corpus import stopwords
from nltk.stem.isri import ISRIStemmer
from pyarabic import araby
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

from src import config

FLIP_PARENS = str.maketrans("()", ")(")

nltk.download("stopwords", quiet=True)
TOKENIZER = nltk.WhitespaceTokenizer()
STOPWORDS = set(stopwords.words("arabic"))
STEMMER = ISRIStemmer()


def clean_text(text):
    text = unicodedata.normalize("NFKC", str(text)).replace("ی", "ي")
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Co")
    text = araby.normalize_alef(araby.strip_tatweel(araby.strip_tashkeel(text)))
    return " ".join(text.split())


def preprocess_text(text):
    tokens = TOKENIZER.tokenize(text)
    tokens = [token for token in tokens if token not in STOPWORDS]
    return " ".join(STEMMER.stem(token) for token in tokens)


def load_labor_articles():
    reader = PdfReader(str(config.LABOR_PDF))
    pages = []
    for page in reader.pages[5:-1]:
        page_text = unicodedata.normalize("NFKC", page.extract_text() or "")
        pages.append(page_text.replace("ی", "ي").translate(FLIP_PARENS))

    blocks = []
    current_lines = None

    for line in "\n".join(pages).splitlines():
        stripped = line.strip()
        if stripped.startswith("مادة") and stripped.endswith(":"):
            if current_lines is not None:
                blocks.append(clean_text(" ".join(current_lines)))
            current_lines = []
        elif current_lines is not None:
            if not stripped or "الجريدة الرسمية" in stripped or stripped.isdigit():
                continue
            current_lines.append(stripped)

    if current_lines is not None:
        blocks.append(clean_text(" ".join(current_lines)))

    if len(blocks) != 298:
        raise ValueError(f"Expected 298 Labor Law articles, got {len(blocks)}")

    return [
        {
            "source": config.LABOR_SOURCE,
            "article_number": index + 1,
            "text": text,
        }
        for index, text in enumerate(blocks)
    ]


def load_constitution_articles():
    df = pd.read_csv(config.SOURCE_CSV, keep_default_na=False)
    const_df = df[df["source"] == "constitution"]
    articles = []

    for _, row in const_df.iterrows():
        raw = str(row["Text"]).split("الفهرس")[0]
        if raw.strip().lower() == "nan":
            continue
        parts = [p for p in raw.split("=====") if not p.strip().lower().startswith("page ")]
        text = clean_text(" ".join(parts))
        if len(text) < 10:
            continue

        article_number = int(str(row["Arabic Number"]).strip())
        articles.append(
            {
                "source": config.CONSTITUTION_SOURCE,
                "article_number": article_number,
                "text": text,
            }
        )

    return articles


def build_index(articles):
    config.ARTICLES_CSV.parent.mkdir(parents=True, exist_ok=True)
    config.FAISS_INDEX.parent.mkdir(parents=True, exist_ok=True)

    df = pd.DataFrame(articles).drop_duplicates(subset=["source", "article_number"])
    df["processed_text"] = df["text"].apply(preprocess_text)
    df.to_csv(config.ARTICLES_CSV, index=False, encoding="utf-8-sig")
    articles = df.to_dict("records")

    model = SentenceTransformer(config.EMBEDDING_MODEL)
    passages = [
        f"passage: {item['source']} - مادة {item['article_number']}: {item['text']}"
        for item in articles
    ]
    vectors = model.encode(passages, normalize_embeddings=True, show_progress_bar=True)
    vectors = np.asarray(vectors, dtype="float32")

    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    faiss.write_index(index, str(config.FAISS_INDEX))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    labor_articles = load_labor_articles()
    constitution_articles = load_constitution_articles()
    all_articles = labor_articles + constitution_articles

    print(
        f"Loaded {len(labor_articles)} Labor Law + "
        f"{len(constitution_articles)} Constitution = {len(all_articles)} articles"
    )
    build_index(all_articles)
    print(f"Saved articles -> {config.ARTICLES_CSV}")
    print(f"Saved FAISS index -> {config.FAISS_INDEX}")


if __name__ == "__main__":
    main()
