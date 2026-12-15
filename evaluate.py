import sys

import nltk
import pandas as pd
from nltk.translate.bleu_score import SmoothingFunction, sentence_bleu
from rouge_score import rouge_scorer

from src import config
from src.chatbot import LegalChatbot

LABOR = config.LABOR_SOURCE
CONSTITUTION = config.CONSTITUTION_SOURCE

TEST_QUESTIONS = [
    ("ما هي مدة إجازة الوضع للعاملة؟", LABOR, 54),
    ("ما هي مدة الإجازة السنوية للعامل؟", LABOR, 124),
    ("ما هو الحد الأقصى لساعات العمل اليومية والأسبوعية؟", LABOR, 117),
    ("ما هي أقصى مدة لفترة الاختبار في عقد العمل؟", LABOR, 90),
    ("ما هو الحد الأدنى لسن تشغيل الأطفال؟", LABOR, 62),
    ("ما هو أقل سن للتقاعد يجوز تحديده؟", LABOR, 171),
    ("ما هو دين الدولة واللغة الرسمية في الدستور المصري؟", CONSTITUTION, 2),
    ("ما هو حق التعليم في الدستور المصري؟", CONSTITUTION, 19),
    ("ماذا يقول الدستور عن حرية الفكر والرأي؟", CONSTITUTION, 65),
    ("من يعد طفلا وفقا للدستور المصري؟", CONSTITUTION, 80),
]

HUMAN_CRITERIA = [
    "Relevance",
    "Correctness",
    "Coherence",
    "Fluency",
    "Helpfulness",
    "Context awareness",
    "Safety",
]


def human_evaluation(rows):
    scores = []
    for row in rows:
        print("\nالسؤال:", row["question"])
        print("الإجابة:", row["answer"])
        scores.append(
            {
                "question": row["question"],
                **{c: int(input(f"{c} (1-5): ")) for c in HUMAN_CRITERIA},
            }
        )
    pd.DataFrame(scores).to_csv("human_evaluation.csv", index=False, encoding="utf-8-sig")
    print("Saved human_evaluation.csv")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    articles = pd.read_csv(config.ARTICLES_CSV)
    chatbot = LegalChatbot()
    tokenizer = nltk.WhitespaceTokenizer()
    smoothing = SmoothingFunction().method1
    scorer = rouge_scorer.RougeScorer(["rouge1", "rouge2", "rougeL"], tokenizer=tokenizer)

    rows = []
    for question, source, number in TEST_QUESTIONS:
        reference = articles[
            (articles["source"] == source) & (articles["article_number"] == number)
        ].iloc[0]["text"]
        matches = chatbot.retriever.search(question)
        answer = chatbot.ask(question)
        rouge = scorer.score(reference, answer)
        rows.append(
            {
                "question": question,
                "source": source,
                "article_number": number,
                "hit_at_k": any(
                    m["source"] == source and m["article_number"] == number for m in matches
                ),
                "factual": source in answer and f"المادة {number}" in answer,
                "bleu": sentence_bleu(
                    [tokenizer.tokenize(reference)],
                    tokenizer.tokenize(answer),
                    smoothing_function=smoothing,
                ),
                "rouge1": rouge["rouge1"].fmeasure,
                "rouge2": rouge["rouge2"].fmeasure,
                "rougeL": rouge["rougeL"].fmeasure,
                "answer": answer,
            }
        )

    results = pd.DataFrame(rows)
    results.to_csv("automatic_evaluation.csv", index=False, encoding="utf-8-sig")

    print(f"Retrieval Accuracy (Hit@{config.TOP_K}): {results['hit_at_k'].mean() * 100:.1f}%")
    print(f"Factual Accuracy: {results['factual'].mean() * 100:.1f}%")
    print(f"BLEU: {results['bleu'].mean() * 100:.1f}%")
    print(f"ROUGE-1: {results['rouge1'].mean() * 100:.1f}%")
    print(f"ROUGE-2: {results['rouge2'].mean() * 100:.1f}%")
    print(f"ROUGE-L: {results['rougeL'].mean() * 100:.1f}%")
    print("Saved automatic_evaluation.csv")

    if input("\nتشغيل التقييم البشري؟ (y/n): ").strip().lower() == "y":
        human_evaluation(rows)


if __name__ == "__main__":
    main()
