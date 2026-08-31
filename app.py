from __future__ import annotations

import html
import re
import streamlit as st

st.set_page_config(
    page_title="المستشار | AI Legal Assistant",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

try:
    from rag_engine import ask_legal_question
    BACKEND_IMPORT_ERROR = ""
except Exception as exc:
    ask_legal_question = None
    BACKEND_IMPORT_ERROR = str(exc)

if "question" not in st.session_state:
    st.session_state.question = ""
if "answer" not in st.session_state:
    st.session_state.answer = ""
if "sources" not in st.session_state:
    st.session_state.sources = []

def choose_question(text: str) -> None:
    st.session_state.question = text

def render_arabic_markdown_to_html(md_text: str) -> str:
    """تحويل الـ Markdown إلى HTML نقي ومتحكم به تماماً لتفادي عيوب Streamlit."""
    lines = md_text.strip().split("\n")
    html_out = []
    in_list = False

    for line in lines:
        line_str = line.strip()
        if not line_str:
            continue

        # تحويل النص العريض **text** إلى <strong>text</strong>
        line_formatted = re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", line_str)

        # إذا كان السطر عنوان مستقل (مثلاً **عنوان**)
        if line_str.startswith("**") and line_str.endswith("**") and line_str.count("**") == 2:
            if in_list:
                html_out.append("ul_close")
                in_list = False
            title_text = line_str.replace("**", "").strip()
            html_out.append(f'<div class="section-heading">{html.escape(title_text)}</div>')

        # إذا كانت نقطة (تبدأ بـ - أو * أو •)
        elif line_str.startswith(("-", "*", "•")):
            if not in_list:
                html_out.append("ul_open")
                in_list = True
            item_text = re.sub(r"^[-*•]\s*", "", line_formatted)
            html_out.append(f'<li class="legal-item">{item_text}</li>')

        # نص عادي أو فقرة
        else:
            if in_list:
                html_out.append("ul_close")
                in_list = False
            html_out.append(f'<p class="legal-paragraph">{line_formatted}</p>')

    if in_list:
        html_out.append("ul_close")

    # تجميع الـ HTML النهائي
    final_html = []
    for item in html_out:
        if item == "ul_open":
            final_html.append('<ul class="legal-list">')
        elif item == "ul_close":
            final_html.append('</ul>')
        else:
            final_html.append(item)

    return "".join(final_html)


st.markdown(
    r'''
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800;900&display=swap');

    :root {
        --text: #f5f8ff;
        --muted: #93a6c0;
        --line: rgba(91, 146, 214, .28);
    }

    html { scroll-behavior: smooth; }
    html, body, [class*="css"] { font-family: "Cairo", sans-serif !important; }
    body { direction: rtl; text-align: right; }

    #MainMenu, footer, header,
    [data-testid="stToolbar"],
    [data-testid="stDecoration"],
    [data-testid="stStatusWidget"] { display: none !important; }

    .stApp {
        direction: rtl;
        color: var(--text);
        min-height: 100vh;
        background:
            radial-gradient(circle at 52% 8%, rgba(0, 111, 235, .54) 0%, rgba(0, 76, 166, .22) 24%, transparent 47%),
            radial-gradient(circle at 88% 70%, rgba(0, 180, 218, .18) 0%, transparent 35%),
            radial-gradient(circle at 8% 92%, rgba(0, 132, 190, .25) 0%, transparent 29%),
            linear-gradient(135deg, #02081a 0%, #04142b 50%, #001b2f 100%);
        background-attachment: fixed;
    }

    .stApp::before {
        content: "";
        position: fixed;
        inset: 0;
        pointer-events: none;
        background: radial-gradient(circle at center, transparent 43%, rgba(0,0,0,.27) 100%);
        z-index: 0;
    }

    [data-testid="stAppViewContainer"] > .main { position: relative; z-index: 1; }
    .block-container { max-width: 1240px !important; padding: 29px 34px 85px !important; }

    .topbar {
        width: 100%;
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        direction: ltr;
        margin-bottom: 130px;
    }

    .start-chat {
        direction: rtl;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 13px;
        min-width: 205px;
        padding: 15px 25px;
        border: 1px solid rgba(132, 224, 255, .65);
        border-radius: 999px;
        background: linear-gradient(110deg, #0878ef, #06bce9);
        box-shadow: 0 9px 30px rgba(0, 131, 255, .28), inset 0 1px 0 rgba(255,255,255,.25);
        color: white !important;
        text-decoration: none !important;
        font-weight: 800;
        font-size: 19px;
        transition: .2s ease;
    }
    .start-chat:hover { transform: translateY(-2px); filter: brightness(1.06); }

    .brand { direction: rtl; display: flex; align-items: center; gap: 15px; text-align: right; }
    .brand-icon {
        width: 57px;
        height: 57px;
        display: grid;
        place-items: center;
        border-radius: 50%;
        background: linear-gradient(145deg, #087cf4, #04bde8);
        box-shadow: 0 8px 28px rgba(0,149,255,.25);
    }
    .brand-title { font-size: 29px; line-height: 1.05; font-weight: 900; color: #f8faff; }
    .brand-subtitle { direction: ltr; margin-top: 7px; font-family: Arial,sans-serif !important; font-size: 14px; color: #9cabbe; }

    .hero { max-width: 1180px; margin: auto; text-align: center; }
    .rag-badge {
        width: fit-content;
        margin: 0 auto 44px;
        padding: 8px 24px;
        border-radius: 999px;
        border: 1px solid rgba(60,128,213,.36);
        background: rgba(5,28,64,.68);
        color: #93a9c6;
        font-size: 16px;
        font-weight: 600;
    }
    .rag-badge .spark { margin-right: 8px; color: #26d8ff; font-size: 22px; vertical-align: -2px; }
    .hero h1 {
        margin: 0;
        color: #f5f7fc;
        font-size: clamp(52px, 6.6vw, 92px);
        line-height: 1.25;
        letter-spacing: -2.5px;
        font-weight: 900;
        text-shadow: 0 7px 32px rgba(119,185,255,.08);
    }
    .hero-description {
        max-width: 1050px;
        margin: 25px auto 52px;
        color: #92a5bf;
        font-size: clamp(18px, 2.05vw, 27px);
        line-height: 1.85;
        font-weight: 500;
    }
    #legal-form-anchor { scroll-margin-top: 20px; }

    div[data-testid="stForm"] {
        border: 1px solid var(--line) !important;
        border-radius: 36px !important;
        padding: 13px 18px !important;
        background: rgba(5,23,53,.70) !important;
        box-shadow: 0 20px 70px rgba(0,0,0,.15), inset 0 1px 0 rgba(255,255,255,.025);
        margin-bottom: 30px;
    }
    div[data-testid="stForm"] > div { gap: 14px !important; }
    div[data-testid="stForm"] [data-testid="stTextInput"] { direction: rtl; }
    div[data-testid="stForm"] [data-testid="stTextInput"] > div { background: transparent !important; }
    div[data-testid="stForm"] [data-testid="stTextInput"] input {
        direction: rtl !important;
        text-align: right !important;
        min-height: 60px;
        padding: 7px 17px !important;
        border: 0 !important;
        outline: 0 !important;
        border-radius: 0 !important;
        background: transparent !important;
        color: #f4f7fc !important;
        caret-color: #23bfff;
        box-shadow: none !important;
        font-family: "Cairo",sans-serif !important;
        font-size: 21px !important;
        font-weight: 500;
    }
    div[data-testid="stForm"] [data-testid="stTextInput"] input::placeholder { color: #8ea2bd !important; opacity: 1; }
    div[data-testid="stForm"] [data-testid="InputInstructions"] { display: none !important; }
    div[data-testid="stForm"] [data-testid="stFormSubmitButton"] button {
        min-height: 64px !important;
        border: 0 !important;
        border-radius: 27px !important;
        background: linear-gradient(110deg,#087bf4,#04c2eb) !important;
        color: white !important;
        box-shadow: 0 9px 25px rgba(0,139,255,.22) !important;
        font-family: "Cairo",sans-serif !important;
        font-size: 20px !important;
        font-weight: 800 !important;
    }
    div[data-testid="stForm"] [data-testid="stFormSubmitButton"] button:hover { transform: translateY(-1px); filter: brightness(1.08); }

    div[data-testid="stButton"] button {
        min-height: 52px;
        border: 1px solid rgba(87,138,201,.28) !important;
        border-radius: 999px !important;
        background: rgba(5,24,55,.62) !important;
        color: #9bacc2 !important;
        font-family: "Cairo",sans-serif !important;
        font-size: 16px !important;
        font-weight: 600 !important;
        transition: .2s ease;
    }
    div[data-testid="stButton"] button:hover {
        color: #eff8ff !important;
        border-color: rgba(21,185,238,.58) !important;
        background: rgba(7,38,76,.82) !important;
        transform: translateY(-1px);
    }

    /* تنسيقات الإجابة النهائية المصممة يدوياً */
    .answer-card {
        margin-top: 42px;
        padding: 32px 36px;
        border: 1px solid rgba(82,143,208,.27);
        border-radius: 28px;
        background: rgba(4,22,49,.84);
        box-shadow: 0 18px 65px rgba(0,0,0,.18);
        direction: rtl !important;
        text-align: right !important;
    }

    .answer-title {
        margin-bottom: 24px;
        color: #f5f8ff;
        font-size: 24px;
        font-weight: 800;
        border-bottom: 1px solid rgba(255,255,255,0.1);
        padding-bottom: 12px;
    }

    .section-heading {
        color: #38bdf8;
        font-size: 20px;
        font-weight: 800;
        margin-top: 24px;
        margin-bottom: 12px;
        border-right: 4px solid #0284c7;
        padding-right: 10px;
        direction: rtl !important;
        text-align: right !important;
    }

    .legal-paragraph {
        color: #e2e8f0;
        font-size: 17px;
        line-height: 1.9;
        margin-bottom: 16px;
        direction: rtl !important;
        text-align: right !important;
    }

    .legal-list {
        margin: 10px 0 20px 0 !important;
        padding-right: 24px !important;
        padding-left: 0 !important;
        list-style-type: disc !important;
        direction: rtl !important;
    }

    .legal-item {
        color: #cbd5e1;
        font-size: 17px;
        line-height: 1.9;
        margin-bottom: 10px;
        direction: rtl !important;
        text-align: right !important;
    }

    .sources-title {
        margin: 35px 0 18px;
        color: #f4f8ff;
        font-size: 20px;
        font-weight: 800;
        border-top: 1px solid rgba(255,255,255,0.1);
        padding-top: 22px;
    }

    .source-card {
        margin-top: 14px;
        padding: 16px 20px;
        border-radius: 18px;
        border: 1px solid rgba(83,140,203,.22);
        background: rgba(6,31,64,.58);
        direction: rtl !important;
        text-align: right !important;
    }

    .source-label { color: #58d3ff; font-weight: 800; margin-bottom: 8px; font-size: 16px; }
    .source-text { color: #9eafc4; font-size: 14px; line-height: 1.9; }

    @media (max-width: 800px) {
        .block-container { padding: 20px 15px 65px !important; }
        .topbar { margin-bottom: 78px; align-items: center; }
        .start-chat { min-width: unset; padding: 11px 15px; font-size: 14px; }
        .brand-icon { width: 46px; height: 46px; }
        .brand-title { font-size: 22px; }
        .brand-subtitle { font-size: 11px; }
        .rag-badge { margin-bottom: 30px; padding: 7px 15px; font-size: 12px; }
        .hero h1 { font-size: clamp(40px,12vw,60px); line-height: 1.32; letter-spacing: -1.5px; }
        .hero-description { margin: 20px auto 38px; font-size: 17px; }
        div[data-testid="stForm"] { border-radius: 28px !important; padding: 12px !important; }
        div[data-testid="stForm"] [data-testid="stTextInput"] input { min-height: 54px; font-size: 17px !important; }
        div[data-testid="stForm"] [data-testid="stFormSubmitButton"] button { min-height: 55px !important; font-size: 17px !important; }
    }
    </style>
    ''',
    unsafe_allow_html=True,
)

st.markdown(
    r'''
    <div class="topbar">
        <a class="start-chat" href="#legal-form-anchor">
            <span>ابدأ المحادثة</span>
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M20 15.5A3.5 3.5 0 0 1 16.5 19H8l-4 3V7.5A3.5 3.5 0 0 1 7.5 4h9A3.5 3.5 0 0 1 20 7.5v8Z" stroke="white" stroke-width="2" stroke-linejoin="round"/>
            </svg>
        </a>
        <div class="brand">
            <div class="brand-icon">
                <svg width="32" height="32" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M32 10v42M20 16h24M14 23l-8 16h16l-8-16Zm36 0-8 16h16l-8-16Z" stroke="white" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
                    <path d="M7 39c1.5 6 12.5 6 14 0M43 39c1.5 6 12.5 6 14 0M23 53h18" stroke="white" stroke-width="4" stroke-linecap="round"/>
                </svg>
            </div>
            <div>
                <div class="brand-title">المستشار</div>
                <div class="brand-subtitle">AI Legal Assistant</div>
            </div>
        </div>
    </div>
    <section class="hero">
        <div class="rag-badge"><span class="spark">✧</span>مدعوم بتقنية RAG وقاعدة القوانين المصرية</div>
        <h1>مساعدك القانوني الذكي<br>في القانون المصري</h1>
        <div class="hero-description">اطرح أي سؤال قانوني واحصل على إجابات دقيقة مدعومة بمواد القوانين المصرية والمراجع الرسمية.</div>
    </section>
    <div id="legal-form-anchor"></div>
    ''',
    unsafe_allow_html=True,
)

with st.form("legal_question_form", clear_on_submit=False):
    button_col, input_col = st.columns([1.7, 7.3])
    with input_col:
        question = st.text_input(
            "السؤال القانوني",
            key="question",
            placeholder="اكتب سؤالك القانوني هنا...",
            label_visibility="collapsed",
        )
    with button_col:
        submitted = st.form_submit_button("←  اسأل الآن", use_container_width=True)

row_1_left, row_1_right = st.columns(2, gap="small")
with row_1_right:
    st.button(
        "✧  ما هي حقوق العامل عند الفصل التعسفي؟",
        use_container_width=True,
        on_click=choose_question,
        args=("ما هي حقوق العامل عند الفصل التعسفي؟",),
    )
with row_1_left:
    st.button(
        "✧  ما هي إجراءات القبض والحبس الاحتياطي؟",
        use_container_width=True,
        on_click=choose_question,
        args=("ما هي إجراءات القبض والحبس الاحتياطي؟",),
    )

row_2_left, row_2_right = st.columns(2, gap="small")
with row_2_right:
    st.button(
        "✧  ما عقوبة اختراق حساب شخص آخر؟",
        use_container_width=True,
        on_click=choose_question,
        args=("ما عقوبة اختراق حساب شخص آخر؟",),
    )
with row_2_left:
    st.button(
        "✧  ما هي عقوبة الضرب المفضي إلى عاهة؟",
        use_container_width=True,
        on_click=choose_question,
        args=("ما هي عقوبة الضرب المفضي إلى عاهة مستديمة؟",),
    )

if submitted:
    clean_question = question.strip()
    if not clean_question:
        st.warning("اكتبي السؤال القانوني أولًا.")
    elif ask_legal_question is None:
        st.error("تعذر تحميل محرك الـRAG: " + BACKEND_IMPORT_ERROR)
    else:
        with st.spinner("جاري البحث داخل القوانين المصرية وصياغة الإجابة..."):
            try:
                result = ask_legal_question(clean_question)
                st.session_state.answer = str(result.get("answer", ""))
                st.session_state.sources = result.get("sources", [])
            except Exception as exc:
                st.session_state.answer = ""
                st.session_state.sources = []
                st.error(str(exc))

if st.session_state.answer:
    container = st.container()
    with container:
        formatted_answer_html = render_arabic_markdown_to_html(st.session_state.answer)
        
        sources_html = ""
        if st.session_state.sources:
            source_cards = []
            for source in st.session_state.sources:
                label = html.escape(
                    f"المادة {source['article_no']} — {source['law_name']} "
                    f"رقم {source['law_number']} لسنة {source['law_year']}"
                )
                text = html.escape(source["text"])
                source_cards.append(
                    f'<div class="source-card"><div class="source-label">{label}</div>'
                    f'<div class="source-text">{text}</div></div>'
                )
            sources_html = (
                '<div class="sources-title">المصادر القانونية المسترجعة</div>'
                + "".join(source_cards)
            )

        full_card_html = f'''
        <div class="answer-card">
            <div class="answer-title">⚖️ الإجابة القانونية</div>
            {formatted_answer_html}
            {sources_html}
        </div>
        '''
        
        st.markdown(full_card_html, unsafe_allow_html=True)
