# المستشار — Legal RAG Streamlit

نسخة جاهزة من مشروع المساعد القانوني المصري، وتشمل الواجهة ومحرك الاسترجاع والـArtifacts.

## محتويات المشروع

```text
legal_rag_streamlit_final/
├── app.py
├── rag_engine.py
├── requirements.txt
├── artifacts/
│   ├── chunks_df.parquet
│   ├── articles_df.parquet
│   ├── chunk_embeddings.npy
│   ├── bm25_tokenized_corpus.pkl
│   └── metadata.json
└── .streamlit/
    ├── config.toml
    └── secrets.toml.example
```

## تجربة المشروع محليًا

يفضل استخدام Python 3.11.

```bash
python -m venv .venv
```

على Windows:

```bash
.venv\Scripts\activate
```

على macOS أو Linux:

```bash
source .venv/bin/activate
```

ثم:

```bash
pip install -r requirements.txt
```

أنشئي ملفًا باسم:

```text
.streamlit/secrets.toml
```

وضعي داخله:

```toml
GROQ_API_KEY = "مفتاحك"
GROQ_MODEL = "llama-3.3-70b-versatile"
EMBEDDING_MODEL = "intfloat/multilingual-e5-small"
```

ثم شغلي:

```bash
streamlit run app.py
```

## الرفع على GitHub

ارفعي **محتويات المجلد** إلى Repository جديد، بحيث يظهر ملف `app.py` مباشرة في الصفحة الرئيسية للـRepository.

أوامر Git الاختيارية:

```bash
git init
git add .
git commit -m "Deploy Egyptian Legal RAG app"
git branch -M main
git remote add origin https://github.com/USERNAME/REPOSITORY.git
git push -u origin main
```

لا ترفعي ملف `.streamlit/secrets.toml` ولا تضعي مفتاح Groq داخل الكود.

## النشر على Streamlit

1. اربطي Streamlit بحساب GitHub.
2. اختاري الـRepository والفرع `main`.
3. اكتبي في Main file path: `app.py`.
4. افتحي App settings ثم Secrets.
5. الصقي محتوى `secrets.toml.example` بعد وضع مفتاح Groq الحقيقي.
6. اضغطي Deploy.

## ملاحظات مهمة

- أول تشغيل قد يكون أبطأ لأن موديل Embeddings يُحمّل لأول مرة.
- ملف `chunk_embeddings.npy` مرتبط بالموديل `intfloat/multilingual-e5-small`.
- قاعدة المشروع تحتوي على 1640 مقطعًا من 7 قوانين مصرية.
- التطبيق يقدم معلومات عامة ولا يغني عن المحامي أو عن مراجعة أحدث نسخة رسمية من القانون.
