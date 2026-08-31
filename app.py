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
if "asked" not in st.session_state:
    st.session_state.asked = False
if "page" not in st.session_state:
    st.session_state.page = "home"

PRACTICE_AREAS = [
    ("🏢", "قانون الشركات", "ما هي إجراءات تأسيس شركة ذات مسئولية محدودة؟"),
    ("🤝", "القانون التجاري", "ما هي الالتزامات القانونية للشركات وفقًا للقانون المصري؟"),
    ("👥", "قانون العمل", "ما هي حقوق العامل عند الفصل التعسفي؟"),
    ("💰", "قانون الضرائب", "ما هي المواعيد القانونية لتقديم الإقرار الضريبي؟"),
    ("⚖️", "القانون المدني", "ما هي أحكام المسئولية التقصيرية في القانون المدني؟"),
    ("🛡️", "القانون الجنائي", "ما هي عقوبة الضرب المفضي إلى عاهة مستديمة؟"),
    ("📈", "قانون الاستثمار", "ما هي الضمانات الممنوحة للمستثمر الأجنبي؟"),
    ("💡", "الملكية الفكرية", "كيف يتم تسجيل براءة اختراع في مصر؟"),
    ("🔒", "الجرائم الإلكترونية", "ما عقوبة اختراق حساب شخص آخر؟"),
    ("🏦", "البنوك والتمويل", "ما هي القواعد المنظمة لعمليات الإقراض المصرفي؟"),
    ("🏠", "القانون العقاري", "ما هي إجراءات تسجيل عقد بيع عقار؟"),
    ("👨‍👩‍👧", "قانون الأسرة", "ما هي إجراءات إثبات النسب في القانون المصري؟"),
]

SECURITY_POINTS = [
    ("🔐", "حماية البيانات القانونية", "تشفير متقدم وحماية كاملة للبيانات"),
    ("📜", "مصادر قانونية موثوقة", "الجريدة الرسمية والمصادر الحكومية المعتمدة"),
    ("🧩", "صلاحيات حسب الدور", "تحكم دقيق في الصلاحيات والوصول"),
    ("🕶️", "خصوصية الشركات", "سياسات خصوصية صارمة وعزل تام للبيانات"),
    ("🧾", "سجل المراجعة", "سجل كامل لكل النشاطات وعمليات البحث"),
    ("📡", "مراقبة تنظيمية مستمرة", "متابعة مستمرة للتحديثات القانونية"),
]

QUICK_QUESTIONS = [
    "ما هي حقوق العامل عند الفصل التعسفي؟",
    "ما عقوبة اختراق حساب شخص آخر؟",
    "ما هي إجراءات القبض والحبس الاحتياطي؟",
    "ما هي عقوبة الضرب المفضي إلى عاهة مستديمة؟",
]


def go_to_chat(prefill: str = "") -> None:
    if prefill:
        st.session_state.question = prefill
    st.session_state.page = "chat"


def go_home() -> None:
    st.session_state.page = "home"


def render_arabic_markdown_to_html(md_text: str) -> str:
    """تحويل الـ Markdown إلى HTML نقي ومتحكم به تماماً لتفادي عيوب Streamlit."""
    lines = md_text.strip().split("\n")
    html_out = []
    in_list = False

    for line in lines:
        line_str = line.strip()
        if not line_str:
            continue

        line_formatted = re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", line_str)

        if line_str.startswith("**") and line_str.endswith("**") and line_str.count("**") == 2:
            if in_list:
                html_out.append("ul_close")
                in_list = False
            title_text = line_str.replace("**", "").strip()
            html_out.append(f'<div class="section-heading">{html.escape(title_text)}</div>')

        elif line_str.startswith(("-", "*", "•")):
            if not in_list:
                html_out.append("ul_open")
                in_list = True
            item_text = re.sub(r"^[-*•]\s*", "", line_formatted)
            html_out.append(f'<li class="legal-item">{item_text}</li>')

        else:
            if in_list:
                html_out.append("ul_close")
                in_list = False
            html_out.append(f'<p class="legal-paragraph">{line_formatted}</p>')

    if in_list:
        html_out.append("ul_close")

    final_html = []
    for item in html_out:
        if item == "ul_open":
            final_html.append('<ul class="legal-list">')
        elif item == "ul_close":
            final_html.append("</ul>")
        else:
            final_html.append(item)

    return "".join(final_html)


def render_answer(container) -> None:
    """يرسم فقاعة السؤال وكارت الإجابة والمصادر داخل الحاوية المعطاة."""
    with container:
        st.markdown(
            f'<div class="chat-user-bubble">{html.escape(st.session_state.question)}</div>',
            unsafe_allow_html=True,
        )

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
                f'<div class="sources-title">المصادر القانونية المسترجعة ({len(source_cards)})</div>'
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


def ask(clean_question: str) -> None:
    if not clean_question:
        st.warning("اكتبي السؤال القانوني أولًا.")
        return
    if ask_legal_question is None:
        st.error("تعذر تحميل محرك الـRAG: " + BACKEND_IMPORT_ERROR)
        return
    with st.spinner("جاري البحث داخل القوانين المصرية وصياغة الإجابة..."):
        try:
            result = ask_legal_question(clean_question)
            st.session_state.answer = str(result.get("answer", ""))
            st.session_state.sources = result.get("sources", [])
            st.session_state.asked = True
        except Exception as exc:
            st.session_state.answer = ""
            st.session_state.sources = []
            st.error(str(exc))


# ============================================================================
# CSS
# ============================================================================
st.markdown(
    r'''
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800;900&display=swap');

    :root {
        --navy-950: #04060f;
        --navy-900: #071022;
        --navy-800: #0a1a34;
        --navy-700: #0f2547;
        --blue: #1573d6;
        --cyan: #26c6f2;
        --gold: #c9963a;
        --gold-light: #e8c27a;
        --text: #f4f7fc;
        --muted: #8fa1bd;
        --line: rgba(190, 160, 100, .22);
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
            radial-gradient(circle at 78% 12%, rgba(201, 150, 58, .16) 0%, transparent 38%),
            radial-gradient(circle at 10% 85%, rgba(21, 115, 214, .18) 0%, transparent 32%),
            linear-gradient(160deg, #03040c 0%, #071022 45%, #04101f 100%);
        background-attachment: fixed;
    }
    [data-testid="stAppViewContainer"] > .main { position: relative; z-index: 1; }
    .block-container { max-width: 1240px !important; padding: 34px 0 60px !important; }

    /* ---------- shared buttons ---------- */
    div[data-testid="stButton"] button {
        border-radius: 12px; border: 1px solid var(--line);
        background: rgba(255,255,255,.03); color: var(--text);
        font-weight: 700; font-family: "Cairo", sans-serif;
    }

    .st-key-cta_pill div[data-testid="stButton"] button,
    .st-key-cta_pill_2 div[data-testid="stButton"] button,
    .st-key-cta_pill_3 div[data-testid="stButton"] button {
        border-radius: 999px !important; border: none !important; padding: 16px 30px !important;
        background: linear-gradient(110deg, var(--gold-light), var(--gold)) !important;
        color: #241a08 !important; font-weight: 800 !important; font-size: 16px !important;
        box-shadow: 0 10px 28px rgba(201,150,58,.28);
    }

    .st-key-back_btn div[data-testid="stButton"] button {
        border-radius: 999px !important; border: 1px solid var(--line) !important;
        background: rgba(255,255,255,.03) !important; padding: 8px 18px !important;
        font-size: 13px !important; font-weight: 700 !important;
    }

    .st-key-chat_chips div[data-testid="stButton"] button {
        border-radius: 999px !important; border: 1px solid var(--line) !important;
        background: rgba(255,255,255,.03) !important; padding: 10px 16px !important;
        font-size: 13px !important; font-weight: 600 !important; color: #cdd8ea !important;
    }
    .st-key-chat_chips div[data-testid="stButton"] button:hover {
        border-color: var(--gold) !important; color: var(--gold-light) !important;
    }

    .st-key-practice_grid div[data-testid="column"] div[data-testid="stButton"] button {
        width: 100%; min-height: 100px; border-radius: 18px !important;
        border: 1px solid var(--line) !important; background: rgba(9,20,42,.55) !important;
        color: var(--text) !important; font-size: 14px !important; font-weight: 700 !important;
        white-space: pre-line; line-height: 1.9;
    }
    .st-key-practice_grid div[data-testid="column"] div[data-testid="stButton"] button:hover {
        border-color: var(--gold) !important; background: rgba(201,150,58,.08) !important;
    }

    /* ---------- NAVBAR ---------- */
    .navbar {
        display: flex; align-items: center; justify-content: space-between;
        padding: 4px 4px 26px; border-bottom: 1px solid var(--line); margin-bottom: 10px;
        flex-wrap: wrap; gap: 14px; direction: ltr;
    }
    .nav-brand { display: flex; align-items: center; gap: 12px; direction: rtl; }
    .nav-logo {
        width: 44px; height: 44px; border-radius: 12px; display: grid; place-items: center;
        background: var(--navy-900); border: 2px solid var(--gold);
    }
    .nav-title { font-size: 20px; font-weight: 900; }
    .nav-subtitle { font-size: 10px; color: var(--muted); letter-spacing: .6px; margin-top: -2px; direction: ltr; }
    .nav-links { display: flex; gap: 26px; font-size: 14px; font-weight: 600; color: #cdd8ea; direction: rtl; }
    .nav-links a { color: inherit; text-decoration: none; opacity: .8; }
    .nav-links a:hover { opacity: 1; color: var(--gold-light); }
    @media (max-width: 900px) { .nav-links { display: none; } }

    /* ---------- HERO ---------- */
    .hero-wrap {
        display: grid; grid-template-columns: 1.05fr .95fr; grid-template-rows: auto 1fr;
        column-gap: 46px; direction: ltr; margin-bottom: 20px;
    }
    .hero-badge {
        grid-column: 2; grid-row: 1; justify-self: end; align-self: start; z-index: 2;
        direction: rtl; display: inline-flex; align-items: center; gap: 8px;
        padding: 10px 20px; border-radius: 999px; border: 1px solid var(--gold);
        background: rgba(7, 16, 34, .78); color: #e9d3a3; font-size: 13px; font-weight: 700;
        margin-top: 4px;
    }
    .hero-text { grid-column: 1; grid-row: 2; direction: rtl; text-align: right; padding-top: 26px; }
    .hero-text h1 {
        margin: 0; font-size: clamp(32px, 3.6vw, 46px); font-weight: 900; line-height: 1.35;
        color: #f7f9fd;
    }
    .hero-text h1 .accent { color: var(--gold-light); }
    .hero-text p.desc {
        color: var(--muted); font-size: 16px; line-height: 1.9; max-width: 480px; margin: 20px 0 26px;
    }
    .hero-divider {
        width: 100%; max-width: 480px; border: none; border-top: 1px dashed var(--line); margin-bottom: 26px;
    }
    .hero-stats { display: flex; gap: 34px; margin-bottom: 30px; }
    .hero-stat { text-align: center; }
    .hero-stat-icon {
        width: 46px; height: 46px; margin: 0 auto 10px; border-radius: 50%;
        border: 1px solid var(--gold); display: grid; place-items: center; color: var(--gold-light);
    }
    .hero-stat-num { font-size: 21px; font-weight: 900; }
    .hero-stat-label { font-size: 12px; color: var(--muted); margin-top: 2px; max-width: 90px; }
    .hero-cta-caption { color: var(--muted); font-size: 13px; margin-top: 10px; }

    .hero-illustration {
        grid-column: 2; grid-row: 1 / span 2; direction: ltr; position: relative;
        border-radius: 28px; overflow: hidden; min-height: 420px;
        background: radial-gradient(circle at 60% 30%, rgba(201,150,58,.14), transparent 55%),
                    linear-gradient(160deg, #050b1a, #0a1830 60%, #050b1a);
        border: 1px solid var(--line); display: flex; align-items: flex-end; justify-content: center;
    }

    @media (max-width: 900px) {
        .hero-wrap { grid-template-columns: 1fr; grid-template-rows: auto auto auto; }
        .hero-badge { grid-column: 1; grid-row: 1; justify-self: start; }
        .hero-text { grid-column: 1; grid-row: 2; }
        .hero-illustration { grid-column: 1; grid-row: 3; min-height: 260px; margin-top: 20px; }
    }

    /* ---------- SECTION SHELL ---------- */
    .section { padding: 60px 4px; }
    .section-dark {
        background: linear-gradient(180deg, var(--navy-900), var(--navy-800));
        border-top: 1px solid var(--line); border-bottom: 1px solid var(--line);
        margin: 0 -100vw; padding: 60px calc(100vw - 1200px + 4px);
    }
    .section-eyebrow { color: var(--gold-light); font-size: 14px; font-weight: 700; margin-bottom: 10px; }
    .section-title { font-size: clamp(24px, 2.6vw, 32px); font-weight: 900; color: #f7f9fd; margin-bottom: 12px; }
    .section-sub { color: var(--muted); font-size: 15px; max-width: 640px; line-height: 1.8; margin-bottom: 30px; }

    /* ---------- DASHBOARD PREVIEW ---------- */
    .dash-card { border: 1px solid var(--line); border-radius: 20px; background: rgba(9,20,42,.7); padding: 20px 22px; height: 100%; }
    .dash-card-title { font-weight: 800; font-size: 14px; margin-bottom: 14px; display: flex; justify-content: space-between; }
    .dash-row { display: flex; justify-content: space-between; align-items: center; padding: 9px 0; border-bottom: 1px dashed var(--line); font-size: 13px; }
    .dash-row:last-child { border-bottom: none; }
    .badge-new { background: rgba(38,198,242,.16); color: #7fe2ff; font-size: 10px; padding: 3px 9px; border-radius: 999px; font-weight: 700; }
    .badge-updated { background: rgba(201,150,58,.16); color: var(--gold-light); font-size: 10px; padding: 3px 9px; border-radius: 999px; font-weight: 700; }
    .donut-wrap { display: flex; align-items: center; gap: 16px; }
    .donut { width: 90px; height: 90px; border-radius: 50%; position: relative; flex-shrink: 0; }
    .donut::after { content: ""; position: absolute; inset: 12px; border-radius: 50%; background: var(--navy-900); }
    .donut-center { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; z-index: 1; }
    .donut-center .num { font-size: 18px; font-weight: 900; }
    .donut-center .lbl { font-size: 9px; color: var(--muted); }
    .legend-dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-left: 8px; }
    .legend-row { display: flex; align-items: center; justify-content: space-between; font-size: 12px; color: #d3ddef; margin-bottom: 6px; }
    .sparkline { display: flex; align-items: flex-end; gap: 4px; height: 42px; margin: 12px 0; }
    .spark-bar { flex: 1; background: linear-gradient(180deg, var(--cyan), var(--blue)); border-radius: 3px 3px 0 0; opacity: .85; }
    .ai-cta-card { text-align: center; padding: 6px 4px; }
    .ai-cta-icon { width: 50px; height: 50px; margin: 0 auto 12px; border-radius: 50%; background: rgba(201,150,58,.14); display: grid; place-items: center; font-size: 22px; }

    /* ---------- ANALYTICS CARDS ---------- */
    .analytics-card { border: 1px solid rgba(255,255,255,.08); border-radius: 20px; background: rgba(255,255,255,.02); padding: 20px 22px; height: 100%; }
    .analytics-label { color: var(--muted); font-size: 12px; font-weight: 700; display: flex; justify-content: space-between; margin-bottom: 8px; }
    .analytics-num { font-size: 28px; font-weight: 900; }
    .analytics-delta { color: #4ade80; font-size: 12px; font-weight: 700; margin-bottom: 12px; }
    .bars-row { display: flex; align-items: flex-end; gap: 9px; height: 84px; margin: 8px 0 4px; }
    .bar { flex: 1; border-radius: 4px 4px 0 0; background: linear-gradient(180deg, var(--gold-light), var(--gold)); }

    /* ---------- SECURITY ---------- */
    .sec-card { text-align: center; padding: 8px; }
    .sec-icon { font-size: 24px; margin-bottom: 8px; }
    .sec-title { font-weight: 800; font-size: 13px; margin-bottom: 4px; }
    .sec-desc { font-size: 12px; color: var(--muted); line-height: 1.7; }

    /* ---------- FOOTER CTA ---------- */
    .footer-cta { text-align: center; border-radius: 26px; padding: 54px 28px; margin-top: 20px;
        background: linear-gradient(135deg, #071022, #0f2547 60%, #071022); border: 1px solid var(--line); }
    .footer-cta h2 { font-size: clamp(22px, 2.8vw, 30px); font-weight: 900; margin-bottom: 10px; }
    .footer-cta p { color: var(--muted); font-size: 15px; margin-bottom: 22px; }

    /* ---------- CHAT PAGE ---------- */
    .chat-title { font-size: clamp(24px, 2.6vw, 32px); font-weight: 900; margin: 4px 0 8px; }
    .chat-sub { color: var(--muted); font-size: 15px; margin-bottom: 24px; }
    div[data-testid="stForm"] {
        border: 1px solid var(--line) !important; border-radius: 26px !important;
        padding: 8px 14px !important; background: rgba(5,17,40,.75) !important;
        box-shadow: 0 16px 46px rgba(0,0,0,.18); margin: 4px 0 22px;
    }
    div[data-testid="stForm"] [data-testid="stTextInput"] input {
        direction: rtl !important; text-align: right !important; min-height: 52px;
        padding: 6px 14px !important; border: 0 !important; outline: 0 !important;
        background: transparent !important; color: #f4f7fc !important; box-shadow: none !important;
        font-family: "Cairo", sans-serif !important; font-size: 16px !important; font-weight: 500;
    }
    div[data-testid="stForm"] [data-testid="stTextInput"] input::placeholder { color: #8ea2bd !important; opacity: 1; }
    div[data-testid="stForm"] [data-testid="stFormSubmitButton"] button {
        min-height: 52px !important; border-radius: 20px !important; border: none !important;
        background: linear-gradient(110deg, var(--gold-light), var(--gold)) !important;
        color: #241a08 !important; font-weight: 800 !important; font-size: 14px !important;
    }
    .chat-user-bubble {
        margin: 22px 0 16px; padding: 13px 19px; border-radius: 18px 18px 4px 18px;
        background: linear-gradient(110deg, #1573d6, #26c6f2); color: white; font-weight: 600;
        max-width: 80%; margin-right: 0; margin-left: auto; text-align: right;
    }
    .answer-card {
        padding: 28px 30px; border: 1px solid rgba(82,143,208,.24); border-radius: 22px;
        background: rgba(4,16,36,.8); box-shadow: 0 16px 50px rgba(0,0,0,.18);
    }
    .answer-title { margin-bottom: 18px; font-size: 19px; font-weight: 800; border-bottom: 1px solid rgba(255,255,255,.1); padding-bottom: 10px; }
    .section-heading { color: #38bdf8; font-size: 17px; font-weight: 800; margin: 20px 0 10px; border-right: 4px solid #0284c7; padding-right: 10px; }
    .legal-paragraph { color: #e2e8f0; font-size: 15px; line-height: 1.9; margin-bottom: 12px; }
    .legal-list { margin: 8px 0 16px !important; padding-right: 22px !important; padding-left: 0 !important; list-style-type: disc !important; }
    .legal-item { color: #cbd5e1; font-size: 15px; line-height: 1.9; margin-bottom: 8px; }
    .sources-title { margin: 24px 0 12px; font-size: 16px; font-weight: 800; border-top: 1px solid rgba(255,255,255,.1); padding-top: 16px; }
    .source-card { margin-top: 10px; padding: 13px 16px; border-radius: 14px; border: 1px solid rgba(83,140,203,.2); background: rgba(6,31,64,.5); }
    .source-label { color: #58d3ff; font-weight: 800; margin-bottom: 5px; font-size: 13px; }
    .source-text { color: #9eafc4; font-size: 12px; line-height: 1.85; }
    .related-panel { border: 1px solid var(--line); border-radius: 20px; background: rgba(9,20,42,.6); padding: 18px 20px; }
    .related-panel-title { font-weight: 800; margin-bottom: 12px; font-size: 14px; }
    .related-item { display: flex; gap: 8px; align-items: flex-start; font-size: 12.5px; color: #cdd8ea; padding: 8px 0; border-bottom: 1px dashed var(--line); }
    .related-item:last-child { border-bottom: none; }
    .empty-state { border: 1px dashed var(--line); border-radius: 20px; padding: 40px 24px; text-align: center; color: var(--muted); font-size: 14px; }
    </style>
    ''',
    unsafe_allow_html=True,
)

# ============================================================================
# NAVBAR (shared)
# ============================================================================
st.markdown(
    '''
    <div class="navbar">
        <div class="nav-brand">
            <div class="nav-logo">
                <svg width="22" height="22" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M32 10v42M20 16h24M14 23l-8 16h16l-8-16Zm36 0-8 16h16l-8-16Z" stroke="#c9963a" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
            </div>
            <div>
                <div class="nav-title">المستشار</div>
                <div class="nav-subtitle">AI LEGAL ASSISTANT</div>
            </div>
        </div>
        <div class="nav-links">
            <a href="#top">الرئيسية</a>
            <a href="#laws">القوانين</a>
            <a href="#intelligence">الذكاء القانوني</a>
            <a href="#trust">الموارد</a>
        </div>
    </div>
    ''',
    unsafe_allow_html=True,
)

# ============================================================================
# PAGE: CHAT
# ============================================================================
if st.session_state.page == "chat":
    with st.container(key="back_btn"):
        st.button("→ الرئيسية", on_click=go_home)

    left, right = st.columns([2.2, 1])
    with left:
        st.markdown(
            '''
            <div class="chat-title">اسألي أي سؤال قانوني</div>
            <div class="chat-sub">احصلي على إجابات دقيقة وموثوقة، مسندة بنصوص القوانين المصرية ومصادرها بالضبط.</div>
            ''',
            unsafe_allow_html=True,
        )

        with st.form("legal_question_form", clear_on_submit=False):
            button_col, input_col = st.columns([1.5, 6.5])
            with input_col:
                question = st.text_input(
                    "السؤال القانوني",
                    key="question",
                    placeholder="اكتبي سؤالك القانوني هنا...",
                    label_visibility="collapsed",
                )
            with button_col:
                submitted = st.form_submit_button("اسألي الآن ←", use_container_width=True)

        with st.container(key="chat_chips"):
            chip_cols = st.columns(2)
            for index, chip_question in enumerate(QUICK_QUESTIONS):
                with chip_cols[index % 2]:
                    st.button(
                        f"✧ {chip_question}",
                        key=f"chip_{index}",
                        use_container_width=True,
                        on_click=go_to_chat,
                        args=(chip_question,),
                    )

        if submitted:
            ask(question.strip())

        answer_area = st.container()
        if st.session_state.asked and st.session_state.answer:
            render_answer(answer_area)
        else:
            with answer_area:
                st.markdown(
                    '<div class="empty-state">💬 اكتبي سؤالك القانوني بالأعلى، أو اختاري سؤالًا جاهزًا لتبدئي المحادثة.</div>',
                    unsafe_allow_html=True,
                )

    with right:
        st.markdown(
            '''
            <div class="related-panel">
                <div class="related-panel-title">💡 كيف يعمل المساعد؟</div>
                <div class="related-item">🎯 فهم للغة الطبيعية والعامية المصرية</div>
                <div class="related-item">📚 استشهادات قانونية دقيقة بالمادة والقانون</div>
                <div class="related-item">🔗 ربط تلقائي بالقوانين واللوائح ذات الصلة</div>
                <div class="related-item">✅ مؤشر ثقة عبر عدد المصادر المسترجعة</div>
            </div>
            ''',
            unsafe_allow_html=True,
        )
        if st.session_state.sources:
            related_items = "".join(
                f'<div class="related-item">📄 {html.escape(s["law_name"])} رقم {html.escape(str(s["law_number"]))}'
                f' لسنة {html.escape(str(s["law_year"]))} — المادة {html.escape(str(s["article_no"]))}</div>'
                for s in st.session_state.sources
            )
            st.markdown(
                f'''
                <div class="related-panel" style="margin-top:16px;">
                    <div class="related-panel-title">📖 اللوائح ذات الصلة</div>
                    {related_items}
                </div>
                ''',
                unsafe_allow_html=True,
            )

    st.stop()

# ============================================================================
# PAGE: HOME
# ============================================================================

# ---------- HERO ----------
st.markdown(
    '''
    <div class="hero-wrap" id="top">
        <div class="hero-badge">
            <span>🛡️</span>
            <span>أدوات قانونية ذكية بمعايير احترافية</span>
        </div>
        <div class="hero-text">
            <h1>مساعدك القانوني الذكي<br><span class="accent">في القانون المصري</span></h1>
            <p class="desc">احصلي على إجابات دقيقة وموثوقة، معتمدة على قوانين مصر والمراجع الرسمية.</p>
            <hr class="hero-divider">
            <div class="hero-stats">
                <div class="hero-stat">
                    <div class="hero-stat-icon">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none"><path d="M12 3l7 3v6c0 4.5-3 8-7 9-4-1-7-4.5-7-9V6l7-3Z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M9 12l2 2 4-4" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
                    </div>
                    <div class="hero-stat-num">100%</div>
                    <div class="hero-stat-label">دقة وموثوقية</div>
                </div>
                <div class="hero-stat">
                    <div class="hero-stat-icon">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none"><path d="M6 3h9l4 4v14a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M9 12h6M9 16h6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
                    </div>
                    <div class="hero-stat-num">50,000+</div>
                    <div class="hero-stat-label">مادة قانونية محدثة</div>
                </div>
                <div class="hero-stat">
                    <div class="hero-stat-icon">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="9" stroke="currentColor" stroke-width="1.8"/><path d="M8 12.5l2.5 2.5L16 9.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
                    </div>
                    <div class="hero-stat-num">معتمد</div>
                    <div class="hero-stat-label">على مراجع رسمية</div>
                </div>
            </div>
        </div>
        <div class="hero-illustration">
            <svg width="100%" height="100%" viewBox="0 0 420 420" preserveAspectRatio="xMidYMax meet" style="max-height:420px;">
                <polygon points="20,300 20,180 60,140 100,190 100,300" fill="#0d1c38" opacity="0.6"/>
                <polygon points="330,300 330,150 370,110 400,160 400,300" fill="#0d1c38" opacity="0.6"/>
                <rect x="120" y="230" width="90" height="60" rx="8" fill="#0f2547" stroke="#c9963a" stroke-width="1.5"/>
                <text x="165" y="266" text-anchor="middle" fill="#e8c27a" font-size="13" font-family="Cairo, sans-serif" font-weight="700">قوانين مصرية</text>
                <rect x="130" y="270" width="90" height="60" rx="8" fill="#0a1a34" stroke="#c9963a" stroke-width="1.5"/>
                <text x="175" y="306" text-anchor="middle" fill="#e8c27a" font-size="12" font-family="Cairo, sans-serif" font-weight="700">المراجع الرسمية</text>
                <line x1="210" y1="60" x2="210" y2="230" stroke="#c9963a" stroke-width="4"/>
                <line x1="150" y1="90" x2="270" y2="90" stroke="#c9963a" stroke-width="4"/>
                <ellipse cx="210" cy="55" rx="9" ry="6" fill="#c9963a"/>
                <line x1="150" y1="90" x2="130" y2="130" stroke="#c9963a" stroke-width="2.5"/>
                <line x1="150" y1="90" x2="170" y2="130" stroke="#c9963a" stroke-width="2.5"/>
                <path d="M118 130 a22 16 0 0 0 44 0 Z" fill="none" stroke="#c9963a" stroke-width="2.5"/>
                <line x1="270" y1="90" x2="250" y2="130" stroke="#c9963a" stroke-width="2.5"/>
                <line x1="270" y1="90" x2="290" y2="130" stroke="#c9963a" stroke-width="2.5"/>
                <path d="M238 130 a22 16 0 0 0 44 0 Z" fill="none" stroke="#c9963a" stroke-width="2.5"/>
                <rect x="195" y="220" width="30" height="14" rx="3" fill="#c9963a"/>
            </svg>
        </div>
    </div>
    ''',
    unsafe_allow_html=True,
)

with st.container(key="cta_pill"):
    cta_col, _ = st.columns([1.4, 2])
    with cta_col:
        st.button("✦ ابدأ المحادثة الآن", use_container_width=True, on_click=go_to_chat)
st.markdown('<div class="hero-cta-caption">اطرحي سؤالك القانوني واحصلي على إجابتك الفورية</div>', unsafe_allow_html=True)

# ---------- DASHBOARD PREVIEW (illustrative — not connected to live data) ----------
st.markdown('<div class="section">', unsafe_allow_html=True)
d1, d2, d3, d4 = st.columns([1.25, 1, 1, 1])
with d1:
    st.markdown(
        '''
        <div class="dash-card">
            <div class="dash-card-title">📋 آخر التشريعات <span style="color:var(--muted);font-weight:500;font-size:12px;">عرض الكل</span></div>
            <div class="dash-row"><span>قانون الشركات رقم 159 لسنة 1981</span><span class="badge-new">جديد</span></div>
            <div class="dash-row"><span>قانون الاستثمار رقم 72 لسنة 2017</span><span class="badge-updated">محدَّث</span></div>
            <div class="dash-row"><span>قانون العمل رقم 14 لسنة 2025</span><span class="badge-updated">محدَّث</span></div>
        </div>
        ''',
        unsafe_allow_html=True,
    )
with d2:
    st.markdown(
        '''
        <div class="dash-card">
            <div class="dash-card-title">تنبيهات الامتثال</div>
            <div class="donut-wrap">
                <div class="donut" style="background:conic-gradient(#ef4444 0% 33%, #c9963a 33% 75%, #3b82f6 75% 100%);">
                    <div class="donut-center"><div class="num">24</div><div class="lbl">إجمالي</div></div>
                </div>
                <div style="flex:1;">
                    <div class="legend-row"><span><span class="legend-dot" style="background:#ef4444;"></span>مرتفع</span><span>8</span></div>
                    <div class="legend-row"><span><span class="legend-dot" style="background:#c9963a;"></span>متوسط</span><span>10</span></div>
                    <div class="legend-row"><span><span class="legend-dot" style="background:#3b82f6;"></span>منخفض</span><span>6</span></div>
                </div>
            </div>
        </div>
        ''',
        unsafe_allow_html=True,
    )
with d3:
    st.markdown(
        '''
        <div class="dash-card">
            <div class="dash-card-title">رؤى قانونية <span style="color:var(--muted);font-weight:500;font-size:12px;">هذا الأسبوع</span></div>
            <div style="font-size:24px;font-weight:900;">128</div>
            <div style="color:#4ade80;font-size:12px;font-weight:700;margin-bottom:4px;">+24% عن الأسبوع الماضي</div>
            <div class="sparkline">
                <div class="spark-bar" style="height:35%;"></div><div class="spark-bar" style="height:55%;"></div>
                <div class="spark-bar" style="height:40%;"></div><div class="spark-bar" style="height:70%;"></div>
                <div class="spark-bar" style="height:50%;"></div><div class="spark-bar" style="height:85%;"></div>
                <div class="spark-bar" style="height:65%;"></div><div class="spark-bar" style="height:95%;"></div>
            </div>
        </div>
        ''',
        unsafe_allow_html=True,
    )
with d4:
    st.markdown(
        '''
        <div class="dash-card ai-cta-card">
            <div class="ai-cta-icon">🔍</div>
            <div style="font-weight:800;margin-bottom:6px;">المساعد القانوني الذكي</div>
            <div style="font-size:12px;color:var(--muted);margin-bottom:14px;">اسألي أي سؤال قانوني بلغة طبيعية</div>
        </div>
        ''',
        unsafe_allow_html=True,
    )
    with st.container(key="cta_pill_2"):
        st.button("ابدئي محادثة ←", key="dash_cta", use_container_width=True, on_click=go_to_chat)
st.markdown('</div>', unsafe_allow_html=True)

# ---------- PRACTICE AREAS ----------
st.markdown('<div class="section" id="laws">', unsafe_allow_html=True)
pc1, pc2 = st.columns([1.3, 2])
with pc1:
    st.markdown(
        '''
        <div class="section-eyebrow">مجالات الممارسة</div>
        <div class="section-title">استكشفي القوانين واللوائح المصرية</div>
        <div class="section-sub">وصول شامل لأهم القوانين واللوائح المصرية، منظّمة حسب مجال الممارسة. اضغطي على أي مجال لتبدئي سؤالًا جاهزًا فيه.</div>
        ''',
        unsafe_allow_html=True,
    )
with pc2:
    with st.container(key="practice_grid"):
        rows = [PRACTICE_AREAS[i:i + 3] for i in range(0, len(PRACTICE_AREAS), 3)]
        for row in rows:
            cols = st.columns(3)
            for col, (icon, label, sample_q) in zip(cols, row):
                with col:
                    st.button(
                        f"{icon}\n{label}",
                        key=f"practice_{label}",
                        use_container_width=True,
                        on_click=go_to_chat,
                        args=(sample_q,),
                    )
st.markdown('</div>', unsafe_allow_html=True)

# ---------- ANALYTICS (illustrative — not connected to live data) ----------
st.markdown('<div class="section-dark" id="intelligence">', unsafe_allow_html=True)
st.markdown(
    '''
    <div class="section-eyebrow">تحليلات قانونية للشركات</div>
    <div class="section-title" style="color:#f7f9fd;">ذكاء قانوني بمعايير المؤسسات</div>
    <div class="section-sub">تحليلات ورؤى تساعد مؤسستك على البقاء ملتزمة، وتقليل المخاطر، واتخاذ قرارات مبنية على معلومات دقيقة.</div>
    ''',
    unsafe_allow_html=True,
)
a1, a2, a3, a4 = st.columns(4)
with a1:
    st.markdown(
        '''
        <div class="analytics-card">
            <div class="analytics-label"><span>اتجاهات التحديثات القانونية</span><span>هذا الشهر</span></div>
            <div class="analytics-num">312</div>
            <div class="analytics-delta">+18% عن الشهر الماضي</div>
            <svg viewBox="0 0 200 60" width="100%" height="60" preserveAspectRatio="none">
                <polyline points="0,45 30,30 60,38 90,20 120,28 150,10 180,18 200,5"
                    fill="none" stroke="#26c6f2" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
        </div>
        ''',
        unsafe_allow_html=True,
    )
with a2:
    st.markdown(
        '''
        <div class="analytics-card" style="text-align:center;">
            <div class="analytics-label"><span>مؤشر الامتثال</span><span></span></div>
            <div class="donut" style="margin:6px auto;background:conic-gradient(var(--gold) 0% 85%, rgba(255,255,255,.08) 85% 100%);">
                <div class="donut-center"><div class="num">85%</div><div class="lbl">ملتزم</div></div>
            </div>
            <div class="analytics-delta" style="margin-top:8px;">+12% تحسّن</div>
        </div>
        ''',
        unsafe_allow_html=True,
    )
with a3:
    st.markdown(
        '''
        <div class="analytics-card" style="text-align:center;">
            <div class="analytics-label"><span>توزيع المخاطر</span><span></span></div>
            <div class="donut" style="margin:6px auto;background:conic-gradient(#ef4444 0% 28%, #c9963a 28% 72%, #3b82f6 72% 100%);">
                <div class="donut-center"><div class="num">64</div><div class="lbl">إجمالي</div></div>
            </div>
        </div>
        ''',
        unsafe_allow_html=True,
    )
with a4:
    st.markdown(
        '''
        <div class="analytics-card">
            <div class="analytics-label"><span>تحليل المستندات</span><span></span></div>
            <div class="analytics-num">1,248</div>
            <div class="analytics-delta">+36 هذا الأسبوع</div>
            <div class="bars-row">
                <div class="bar" style="height:30%;"></div><div class="bar" style="height:55%;"></div>
                <div class="bar" style="height:40%;"></div><div class="bar" style="height:70%;"></div>
                <div class="bar" style="height:50%;"></div><div class="bar" style="height:85%;"></div>
                <div class="bar" style="height:60%;"></div>
            </div>
        </div>
        ''',
        unsafe_allow_html=True,
    )
st.markdown('</div>', unsafe_allow_html=True)

# ---------- SECURITY & TRUST ----------
st.markdown('<div class="section" id="trust">', unsafe_allow_html=True)
st.markdown(
    '''
    <div class="section-eyebrow">الأمان والثقة</div>
    <div class="section-title">أمان وموثوقية بمعايير المؤسسات</div>
    ''',
    unsafe_allow_html=True,
)
sec_cols = st.columns(3)
for index, (icon, title, desc) in enumerate(SECURITY_POINTS):
    with sec_cols[index % 3]:
        st.markdown(
            f'''
            <div class="sec-card">
                <div class="sec-icon">{icon}</div>
                <div class="sec-title">{title}</div>
                <div class="sec-desc">{desc}</div>
            </div>
            ''',
            unsafe_allow_html=True,
        )
st.markdown('</div>', unsafe_allow_html=True)

# ---------- FOOTER CTA ----------
st.markdown(
    '''
    <div class="section">
        <div class="footer-cta">
            <h2>غيّري طريقة تعامل مؤسستك مع القانون المصري</h2>
            <p>انضمي إلى الأفراد والفرق القانونية التي تثق في المستشار لدعم قراراتها القانونية.</p>
        </div>
    </div>
    ''',
    unsafe_allow_html=True,
)
with st.container(key="cta_pill_3"):
    f_col1, f_col2, f_col3 = st.columns([1, 1, 1])
    with f_col2:
        st.button("اسألي المساعد القانوني الآن ←", use_container_width=True, on_click=go_to_chat, key="footer_cta_btn")
