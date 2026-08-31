from __future__ import annotations

import html
import re
import streamlit as st

st.set_page_config(
    page_title="المستشار | AI Legal Intelligence",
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


# ----------------------------------------------------------------------------
# CSS
# ----------------------------------------------------------------------------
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
        --gold: #d8a44c;
        --gold-light: #f0c77e;
        --text: #f4f7fc;
        --muted: #8fa1bd;
        --line: rgba(120, 160, 220, .18);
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
            radial-gradient(circle at 50% 0%, rgba(21, 115, 214, .40) 0%, rgba(10, 26, 52, .18) 26%, transparent 48%),
            radial-gradient(circle at 90% 65%, rgba(38, 198, 242, .14) 0%, transparent 35%),
            radial-gradient(circle at 6% 90%, rgba(216, 164, 76, .10) 0%, transparent 30%),
            linear-gradient(160deg, #03040c 0%, #071022 45%, #04101f 100%);
        background-attachment: fixed;
    }

    .stApp::before {
        content: "";
        position: fixed;
        inset: 0;
        pointer-events: none;
        background: radial-gradient(circle at center, transparent 45%, rgba(0,0,0,.28) 100%);
        z-index: 0;
    }

    [data-testid="stAppViewContainer"] > .main { position: relative; z-index: 1; }
    .block-container { max-width: 1280px !important; padding: 0 0 60px !important; }

    /* ---------- NAVBAR ---------- */
    .navbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 20px 8px 22px;
        border-bottom: 1px solid var(--line);
        margin-bottom: 54px;
        flex-wrap: wrap;
        gap: 14px;
    }
    .nav-brand { display: flex; align-items: center; gap: 12px; }
    .nav-logo {
        width: 42px; height: 42px; border-radius: 11px;
        background: linear-gradient(150deg, var(--gold-light), var(--gold));
        display: grid; place-items: center;
        box-shadow: 0 6px 18px rgba(216,164,76,.28);
    }
    .nav-title { font-size: 21px; font-weight: 900; letter-spacing: .2px; }
    .nav-subtitle { font-size: 11px; color: var(--muted); letter-spacing: .5px; margin-top: -2px; }
    .nav-links { display: flex; gap: 28px; font-size: 15px; font-weight: 600; color: #cdd8ea; }
    .nav-links a { color: inherit; text-decoration: none; opacity: .85; transition: .2s; }
    .nav-links a:hover { opacity: 1; color: var(--gold-light); }
    .nav-actions { display: flex; align-items: center; gap: 16px; }
    .nav-login { font-size: 14px; font-weight: 700; color: #cdd8ea; text-decoration: none; }
    .nav-demo {
        padding: 10px 22px; border-radius: 999px; font-size: 14px; font-weight: 800;
        background: linear-gradient(110deg, var(--gold-light), var(--gold));
        color: #24160a; text-decoration: none;
    }
    @media (max-width: 900px) { .nav-links { display: none; } }

    /* ---------- HERO ---------- */
    .hero { max-width: 900px; padding: 0 8px; margin-bottom: 56px; }
    .hero h1 {
        margin: 0; color: #f7f9fd; font-size: clamp(38px, 5vw, 58px);
        line-height: 1.28; font-weight: 900; letter-spacing: -1px;
    }
    .hero h1 .accent { color: var(--gold-light); }
    .hero-description {
        max-width: 640px; margin: 22px 0 34px; color: var(--muted);
        font-size: clamp(16px, 1.6vw, 19px); line-height: 1.85; font-weight: 500;
    }
    .hero-ctas { display: flex; gap: 16px; margin-bottom: 46px; flex-wrap: wrap; }
    .hero-cta-primary, .hero-cta-secondary {
        padding: 14px 28px; border-radius: 999px; font-size: 15px; font-weight: 800;
        text-decoration: none; display: inline-flex; align-items: center; gap: 8px;
    }
    .hero-cta-primary { background: linear-gradient(110deg, var(--gold-light), var(--gold)); color: #24160a; }
    .hero-cta-secondary { border: 1px solid var(--line); color: var(--text); background: rgba(255,255,255,.03); }
    .hero-stats { display: flex; gap: 44px; flex-wrap: wrap; }
    .hero-stat-num { font-size: 26px; font-weight: 900; color: var(--gold-light); }
    .hero-stat-label { font-size: 13px; color: var(--muted); margin-top: 2px; }

    /* ---------- SECTION SHELL ---------- */
    .section { padding: 70px 8px; }
    .section-dark {
        background: linear-gradient(180deg, var(--navy-900), var(--navy-800));
        border-top: 1px solid var(--line); border-bottom: 1px solid var(--line);
        margin: 0 -100vw; padding: 70px calc(100vw - 1240px + 8px);
    }
    .section-eyebrow { color: var(--gold-light); font-size: 14px; font-weight: 700; margin-bottom: 10px; }
    .section-title { font-size: clamp(26px, 3vw, 36px); font-weight: 900; color: #f7f9fd; margin-bottom: 12px; }
    .section-sub { color: var(--muted); font-size: 16px; max-width: 680px; line-height: 1.8; margin-bottom: 36px; }

    /* ---------- DASHBOARD PREVIEW ---------- */
    .dash-card {
        border: 1px solid var(--line); border-radius: 22px; background: rgba(9,20,42,.72);
        padding: 22px 24px; height: 100%;
    }
    .dash-card-title { font-weight: 800; font-size: 15px; margin-bottom: 16px; display: flex; justify-content: space-between; }
    .dash-row { display: flex; justify-content: space-between; align-items: center; padding: 10px 0; border-bottom: 1px dashed var(--line); font-size: 14px; }
    .dash-row:last-child { border-bottom: none; }
    .badge-new { background: rgba(38,198,242,.16); color: #7fe2ff; font-size: 11px; padding: 3px 10px; border-radius: 999px; font-weight: 700; }
    .badge-updated { background: rgba(216,164,76,.16); color: var(--gold-light); font-size: 11px; padding: 3px 10px; border-radius: 999px; font-weight: 700; }
    .donut-wrap { display: flex; align-items: center; gap: 18px; }
    .donut { width: 96px; height: 96px; border-radius: 50%; position: relative; flex-shrink: 0; }
    .donut::after { content: ""; position: absolute; inset: 13px; border-radius: 50%; background: var(--navy-900); }
    .donut-center { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; z-index: 1; }
    .donut-center .num { font-size: 20px; font-weight: 900; }
    .donut-center .lbl { font-size: 9px; color: var(--muted); }
    .legend-dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-left: 8px; }
    .legend-row { display: flex; align-items: center; justify-content: space-between; font-size: 13px; color: #d3ddef; margin-bottom: 7px; }
    .sparkline { display: flex; align-items: flex-end; gap: 4px; height: 46px; margin: 14px 0; }
    .spark-bar { flex: 1; background: linear-gradient(180deg, var(--cyan), var(--blue)); border-radius: 3px 3px 0 0; opacity: .85; }
    .ai-cta-card { text-align: center; padding: 8px 4px; }
    .ai-cta-icon { width: 54px; height: 54px; margin: 0 auto 14px; border-radius: 50%; background: rgba(216,164,76,.14); display: grid; place-items: center; font-size: 24px; }

    /* ---------- PRACTICE GRID ---------- */
    div[data-testid="column"] .stButton button {
        width: 100%; min-height: 108px; border-radius: 18px !important;
        border: 1px solid var(--line) !important; background: rgba(9,20,42,.55) !important;
        color: var(--text) !important; font-size: 15px !important; font-weight: 700 !important;
        white-space: pre-line; line-height: 1.9; transition: .2s;
    }
    div[data-testid="column"] .stButton button:hover {
        border-color: rgba(216,164,76,.55) !important; background: rgba(216,164,76,.08) !important;
    }

    /* ---------- ANALYTICS CARDS ---------- */
    .analytics-card {
        border: 1px solid rgba(255,255,255,.08); border-radius: 22px;
        background: rgba(255,255,255,.02); padding: 22px 24px; height: 100%;
    }
    .analytics-label { color: var(--muted); font-size: 13px; font-weight: 700; display: flex; justify-content: space-between; margin-bottom: 8px; }
    .analytics-num { font-size: 30px; font-weight: 900; }
    .analytics-delta { color: #4ade80; font-size: 12px; font-weight: 700; margin-bottom: 14px; }
    .bars-row { display: flex; align-items: flex-end; gap: 10px; height: 90px; margin: 10px 0 6px; }
    .bar { flex: 1; border-radius: 4px 4px 0 0; background: linear-gradient(180deg, var(--gold-light), var(--gold)); }

    /* ---------- AI ASSISTANT SECTION ---------- */
    #ai-assistant { scroll-margin-top: 20px; }
    .chip-row { margin: 18px 0 26px; }

    div[data-testid="stForm"] {
        border: 1px solid var(--line) !important; border-radius: 30px !important;
        padding: 10px 16px !important; background: rgba(5,17,40,.75) !important;
        box-shadow: 0 20px 60px rgba(0,0,0,.18); margin-bottom: 8px;
    }
    div[data-testid="stForm"] [data-testid="stTextInput"] input {
        direction: rtl !important; text-align: right !important; min-height: 56px;
        padding: 6px 16px !important; border: 0 !important; outline: 0 !important;
        background: transparent !important; color: #f4f7fc !important; box-shadow: none !important;
        font-family: "Cairo", sans-serif !important; font-size: 18px !important; font-weight: 500;
    }
    div[data-testid="stForm"] [data-testid="stTextInput"] input::placeholder { color: #8ea2bd !important; opacity: 1; }
    div[data-testid="stForm"] [data-testid="stFormSubmitButton"] button {
        min-height: 56px !important; border-radius: 22px !important; border: none !important;
        background: linear-gradient(110deg, var(--gold-light), var(--gold)) !important;
        color: #24160a !important; font-weight: 800 !important; font-size: 15px !important;
    }

    .chat-user-bubble {
        margin: 26px 0 18px; padding: 14px 20px; border-radius: 18px 18px 4px 18px;
        background: linear-gradient(110deg, #1573d6, #26c6f2); color: white; font-weight: 600;
        max-width: 80%; margin-right: 0; margin-left: auto; text-align: right;
    }
    .answer-card {
        padding: 30px 32px; border: 1px solid rgba(82,143,208,.24); border-radius: 24px;
        background: rgba(4,16,36,.8); box-shadow: 0 18px 55px rgba(0,0,0,.18);
    }
    .answer-title { margin-bottom: 20px; font-size: 20px; font-weight: 800; border-bottom: 1px solid rgba(255,255,255,.1); padding-bottom: 12px; }
    .section-heading { color: #38bdf8; font-size: 18px; font-weight: 800; margin: 22px 0 10px; border-right: 4px solid #0284c7; padding-right: 10px; }
    .legal-paragraph { color: #e2e8f0; font-size: 16px; line-height: 1.9; margin-bottom: 14px; }
    .legal-list { margin: 8px 0 18px !important; padding-right: 22px !important; padding-left: 0 !important; list-style-type: disc !important; }
    .legal-item { color: #cbd5e1; font-size: 16px; line-height: 1.9; margin-bottom: 8px; }
    .sources-title { margin: 28px 0 14px; font-size: 17px; font-weight: 800; border-top: 1px solid rgba(255,255,255,.1); padding-top: 18px; }
    .source-card { margin-top: 12px; padding: 14px 18px; border-radius: 16px; border: 1px solid rgba(83,140,203,.2); background: rgba(6,31,64,.5); }
    .source-label { color: #58d3ff; font-weight: 800; margin-bottom: 6px; font-size: 14px; }
    .source-text { color: #9eafc4; font-size: 13px; line-height: 1.85; }
    .related-panel { border: 1px solid var(--line); border-radius: 22px; background: rgba(9,20,42,.6); padding: 20px 22px; }
    .related-panel-title { font-weight: 800; margin-bottom: 14px; font-size: 15px; }
    .related-item { display: flex; gap: 8px; align-items: flex-start; font-size: 13px; color: #cdd8ea; padding: 9px 0; border-bottom: 1px dashed var(--line); }
    .related-item:last-child { border-bottom: none; }

    /* ---------- SECURITY GRID ---------- */
    .sec-card { text-align: center; padding: 10px 8px; }
    .sec-icon { font-size: 26px; margin-bottom: 10px; }
    .sec-title { font-weight: 800; font-size: 14px; margin-bottom: 5px; }
    .sec-desc { font-size: 12px; color: var(--muted); line-height: 1.7; }

    /* ---------- FOOTER CTA ---------- */
    .footer-cta {
        text-align: center; border-radius: 28px; padding: 60px 30px; margin-top: 30px;
        background: linear-gradient(135deg, #071022, #0f2547 60%, #071022);
        border: 1px solid var(--line);
    }
    .footer-cta h2 { font-size: clamp(24px, 3vw, 34px); font-weight: 900; margin-bottom: 12px; }
    .footer-cta p { color: var(--muted); font-size: 16px; margin-bottom: 28px; }

    @media (max-width: 800px) {
        .section-dark { margin: 0; padding: 50px 8px; }
        .navbar { padding: 16px 4px; }
    }
    </style>
    ''',
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------------
# NAVBAR
# ----------------------------------------------------------------------------
st.markdown(
    '''
    <div class="navbar">
        <div class="nav-brand">
            <div class="nav-logo">
                <svg width="22" height="22" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M32 10v42M20 16h24M14 23l-8 16h16l-8-16Zm36 0-8 16h16l-8-16Z" stroke="#241608" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
            </div>
            <div>
                <div class="nav-title">المستشار</div>
                <div class="nav-subtitle">AI LEGAL INTELLIGENCE</div>
            </div>
        </div>
        <div class="nav-links">
            <a href="#top">الرئيسية</a>
            <a href="#laws">القوانين</a>
            <a href="#intelligence">الذكاء القانوني</a>
            <a href="#ai-assistant">المساعد الذكي</a>
            <a href="#trust">الموارد</a>
        </div>
        <div class="nav-actions">
            <a class="nav-login" href="#">🔒 تسجيل الدخول</a>
            <a class="nav-demo" href="#ai-assistant">اطلب عرضًا تجريبيًا</a>
        </div>
    </div>
    ''',
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------------
# HERO
# ----------------------------------------------------------------------------
st.markdown(
    '''
    <div class="hero" id="top">
        <h1>بوابتك الذكية إلى<br><span class="accent">القانون المصري</span></h1>
        <div class="hero-description">
            ابحثي وافهمي وحلّلي القانون المصري بتقنية قانونية ذكية، مبنية لمساعدتك على اتخاذ قرارات مدروسة في ثوانٍ.
        </div>
        <div class="hero-ctas">
            <a class="hero-cta-primary" href="#laws">استكشفي القوانين ←</a>
            <a class="hero-cta-secondary" href="#ai-assistant">اسألي المساعد القانوني</a>
        </div>
        <div class="hero-stats">
            <div><div class="hero-stat-num">7</div><div class="hero-stat-label">قوانين مصرية مغطّاة</div></div>
            <div><div class="hero-stat-num">1,640</div><div class="hero-stat-label">مقطع قانوني مفهرس</div></div>
            <div><div class="hero-stat-num">24</div><div class="hero-stat-label">مجال ممارسة قانونية</div></div>
            <div><div class="hero-stat-num">RAG</div><div class="hero-stat-label">إجابات مسندة بمصادرها</div></div>
        </div>
    </div>
    ''',
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------------
# DASHBOARD PREVIEW (illustrative — not connected to live data)
# ----------------------------------------------------------------------------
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
                <div class="donut" style="background:conic-gradient(#ef4444 0% 33%, #f5a623 33% 75%, #3b82f6 75% 100%);">
                    <div class="donut-center"><div class="num">24</div><div class="lbl">إجمالي</div></div>
                </div>
                <div style="flex:1;">
                    <div class="legend-row"><span><span class="legend-dot" style="background:#ef4444;"></span>مرتفع</span><span>8</span></div>
                    <div class="legend-row"><span><span class="legend-dot" style="background:#f5a623;"></span>متوسط</span><span>10</span></div>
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
            <div style="font-size:26px;font-weight:900;">128</div>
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
            <div style="font-size:12px;color:var(--muted);margin-bottom:16px;">اسألي أي سؤال قانوني بلغة طبيعية</div>
        </div>
        ''',
        unsafe_allow_html=True,
    )
    st.markdown('<a class="hero-cta-secondary" style="display:block;text-align:center;" href="#ai-assistant">ابدئي محادثة ←</a>', unsafe_allow_html=True)
st.markdown('</div>', unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# PRACTICE AREAS
# ----------------------------------------------------------------------------
st.markdown('<div class="section" id="laws">', unsafe_allow_html=True)
pc1, pc2 = st.columns([1.3, 2])
with pc1:
    st.markdown(
        '''
        <div class="section-eyebrow">مجالات الممارسة</div>
        <div class="section-title">استكشفي القوانين واللوائح المصرية</div>
        <div class="section-sub">وصول شامل لأهم القوانين واللوائح المصرية، منظّمة حسب مجال الممارسة القانونية. اضغطي على أي مجال لتبدئي سؤالًا جاهزًا فيه.</div>
        ''',
        unsafe_allow_html=True,
    )
with pc2:
    rows = [PRACTICE_AREAS[i:i + 3] for i in range(0, len(PRACTICE_AREAS), 3)]
    for row in rows:
        cols = st.columns(3)
        for col, (icon, label, sample_q) in zip(cols, row):
            with col:
                st.button(
                    f"{icon}\n{label}",
                    key=f"practice_{label}",
                    use_container_width=True,
                    on_click=choose_question,
                    args=(sample_q,),
                )
st.markdown('</div>', unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# ANALYTICS (illustrative — not connected to live data)
# ----------------------------------------------------------------------------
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
            <div class="donut" style="margin:6px auto;background:conic-gradient(#ef4444 0% 28%, #f5a623 28% 72%, #3b82f6 72% 100%);">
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

# ----------------------------------------------------------------------------
# AI LEGAL ASSISTANT — the functional part
# ----------------------------------------------------------------------------
st.markdown('<div class="section" id="ai-assistant">', unsafe_allow_html=True)
left, right = st.columns([2.3, 1])
with left:
    st.markdown(
        '''
        <div class="section-eyebrow">المساعد القانوني الذكي</div>
        <div class="section-title">اسألي أي سؤال قانوني</div>
        <div class="section-sub">احصلي على إجابات دقيقة وموثوقة، مسندة بنصوص القوانين المصرية، ومصادرها القانونية بالضبط.</div>
        ''',
        unsafe_allow_html=True,
    )

    with st.form("legal_question_form", clear_on_submit=False):
        button_col, input_col = st.columns([1.6, 6.4])
        with input_col:
            question = st.text_input(
                "السؤال القانوني",
                key="question",
                placeholder="اكتبي سؤالك القانوني هنا...",
                label_visibility="collapsed",
            )
        with button_col:
            submitted = st.form_submit_button("اسألي الآن ←", use_container_width=True)

    st.markdown('<div class="chip-row">', unsafe_allow_html=True)
    chip_cols = st.columns(2)
    with chip_cols[0]:
        st.button("✧ ما هي حقوق العامل عند الفصل التعسفي؟", use_container_width=True,
                  on_click=choose_question, args=("ما هي حقوق العامل عند الفصل التعسفي؟",))
        st.button("✧ ما عقوبة اختراق حساب شخص آخر؟", use_container_width=True,
                  on_click=choose_question, args=("ما عقوبة اختراق حساب شخص آخر؟",))
    with chip_cols[1]:
        st.button("✧ ما هي إجراءات القبض والحبس الاحتياطي؟", use_container_width=True,
                  on_click=choose_question, args=("ما هي إجراءات القبض والحبس الاحتياطي؟",))
        st.button("✧ ما هي عقوبة الضرب المفضي إلى عاهة مستديمة؟", use_container_width=True,
                  on_click=choose_question, args=("ما هي عقوبة الضرب المفضي إلى عاهة مستديمة؟",))
    st.markdown('</div>', unsafe_allow_html=True)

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
                    st.session_state.asked = True
                except Exception as exc:
                    st.session_state.answer = ""
                    st.session_state.sources = []
                    st.error(str(exc))

    if st.session_state.asked and st.session_state.answer:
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
st.markdown('</div>', unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# SECURITY & TRUST
# ----------------------------------------------------------------------------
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

# ----------------------------------------------------------------------------
# FOOTER CTA
# ----------------------------------------------------------------------------
st.markdown(
    '''
    <div class="section">
        <div class="footer-cta">
            <h2>غيّري طريقة تعامل مؤسستك مع القانون المصري</h2>
            <p>انضمي إلى الأفراد والفرق القانونية التي تثق في المستشار لدعم قراراتها القانونية.</p>
            <a class="hero-cta-primary" href="#ai-assistant">اسألي المساعد القانوني الآن ←</a>
        </div>
    </div>
    ''',
    unsafe_allow_html=True,
)
