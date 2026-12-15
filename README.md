# ⚖️ الشات بوت القانوني المصري (Egyptian Legal RAG Chatbot)

شات بوت قانوني بنظام **RAG (Retrieval-Augmented Generation)** باللغة العربية يجيب عن الأسئلة اعتمادًا على **قانون العمل المصري رقم 14 لسنة 2025** و**الدستور المصري**، ويراجع ملفات **PDF** والصور (مثل قرار فصل) قانونيًا، ويحفظ سجل المحادثات في `SQLite`.

---

## المميزات

* **تجهيز البيانات (NLP Pipeline):** استخراج المواد من الـ PDF والـ CSV، التنظيف والتطبيع بـ `pyarabic` و`unicodedata`، ثم التقطيع وحذف الكلمات الشائعة والتجذير بـ `nltk` (`WhitespaceTokenizer` + `stopwords` + `ISRIStemmer`) في عمود `processed_text`.
* **البحث الدلالي:** تحويل المواد إلى متجهات بنموذج `intfloat/multilingual-e5-small` وفهرستها في `FAISS`، وتنظيف سؤال المستخدم بـ `pyarabic` قبل البحث، واسترجاع أقرب `3` مواد.
* **توليد الإجابة:** نموذج `google/gemma-4-31b-it` عبر OpenRouter مع إجابة مبنية على المواد المسترجعة فقط.
* **مراجعة المستندات:** رفع ملف `PDF` (نصه يُستخرج بـ `PyMuPDF`) أو صورة (تُرسل مباشرة للنموذج) ومقارنتها بالمواد المسترجعة.
* **سجل المحادثات:** محادثة جديدة، التبديل بين المحادثات، الحذف، وذاكرة سياقية لآخر `6` رسائل، مخزنة في `data/chat_history.db` عبر `SQLModel`.
* **التقييم:** سكريبت `evaluate.py` يقيس دقة الاسترجاع والإجابة ويدعم تقييمًا بشريًا اختياريًا.
* **فصل الواجهة عن المنطق:** `app.py` واجهة `Streamlit` فقط، وكل المنطق داخل `src/` بدون أي استيراد لـ `streamlit`.

---

## التشغيل

1. تثبيت المكتبات:
   ```powershell
   pip install -r requirements.txt
   ```
2. إنشاء ملف `.env` في جذر المشروع:
   ```env
   OPENROUTER_API_KEY=your_api_key_here
   LLM_BASE_URL=https://openrouter.ai/api/v1
   LLM_MODEL=google/gemma-4-31b-it
   ```
3. تجهيز البيانات وبناء الفهرس (مرة واحدة، يحتاج اتصالًا بالإنترنت لتنزيل `stopwords` ونموذج الـ Embeddings):
   ```powershell
   python prepare_data.py
   ```
4. تشغيل الشات بوت:
   ```powershell
   streamlit run app.py
   ```
5. تشغيل التقييم (اختياري):
   ```powershell
   python evaluate.py
   ```

---

## التقييم (`evaluate.py`)

يشغّل `10` أسئلة اختبارية (6 قانون عمل + 4 دستور) ويقارن النتائج بنص المادة الأصلي في `articles.csv`، ثم يطبع النسب ويحفظها في `automatic_evaluation.csv`:

| المقياس | المعنى |
|---|---|
| `Hit@K` | هل ظهرت المادة الصحيحة ضمن أعلى `3` نتائج استرجاع |
| `Factual Accuracy` | هل ذكرت الإجابة اسم القانون ورقم المادة الصحيحين |
| `BLEU` | تطابق الإجابة مع نص المادة (`nltk`) |
| `ROUGE-1 / 2 / L` | تطابق الكلمات والثنائيات وأطول تسلسل مشترك (`rouge_score`) |

في نهاية التشغيل سؤال اختياري `y/n` للتقييم البشري على `7` معايير (`Relevance`, `Correctness`, `Coherence`, `Fluency`, `Helpfulness`, `Context awareness`, `Safety`) من 1 إلى 5، ويُحفظ في `human_evaluation.csv`.

> مقاييس `BLEU` و`ROUGE` تقارن الإجابة بنص المادة كاملًا، لذلك تبدو منخفضة لأن الإجابة ملخّصة. وجودها لا يعني ضعف الاسترجاع.

---

## هيكل المشروع

```text
c:\codes\NLP\
├── app.py                    # واجهة Streamlit (المحادثات + رفع PDF أو صورة)
├── prepare_data.py           # استخراج المواد وتنظيفها ومعالجتها وبناء الفهرس
├── evaluate.py               # تقييم الاسترجاع والإجابات
├── requirements.txt
├── .env                      # مفاتيح OpenRouter (غير مرفوع على Git)
├── src\
│   ├── config.py             # المسارات والإعدادات
│   ├── db.py                 # جدول Message (SQLModel) ودوال حفظ/قراءة/حذف المحادثات
│   ├── retriever.py          # تنظيف السؤال والبحث الدلالي بـ FAISS
│   ├── llm.py                # الاتصال بـ OpenRouter مع آخر 6 رسائل من السجل
│   ├── chatbot.py            # ربط الاسترجاع بتوليد الإجابة
│   ├── file_reader.py        # مراجعة ملفات PDF والصور قانونيًا
│   └── chat_manager.py       # إدارة المحادثات وربطها بقاعدة البيانات
├── data\
│   ├── raw\                  # labor_law_2025.pdf و all_legal_articles.csv
│   ├── processed\articles.csv  # المواد بعد التنظيف (text) والمعالجة (processed_text)
│   └── chat_history.db       # سجل المحادثات
└── index\faiss.index         # فهرس البحث الدلالي
```

---

## ملاحظات

* دقة الإجابات تعتمد على نموذج اللغة، والـ RAG يقلل الهلوسة لكنه لا يمنعها تمامًا. المراجعة القانونية للمستندات إرشادية وليست استشارة قانونية رسمية.
* الملفات `.env` و`*.db` مستبعدة من Git عبر `.gitignore`.
