"""
뉴스 감성 분석 대시보드 v2
- 외부 API 키 불필요
- RSS 피드로 뉴스 수집
- 감성어 사전 기반 분석 (한국어 + 영어)
"""

import streamlit as st
import requests
import feedparser
import re
from datetime import datetime
import plotly.graph_objects as go

# ── 페이지 설정 ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="뉴스 감성 대시보드",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS 스타일 ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;600;700;900&family=Playfair+Display:wght@700&display=swap');

html, body, [class*="css"] {
    font-family: 'Noto Sans KR', sans-serif;
}

/* ── 헤더 ── */
.dashboard-header {
    background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
    border-radius: 16px;
    padding: 2rem 2.5rem;
    margin-bottom: 1.5rem;
    position: relative;
    overflow: hidden;
}
.dashboard-header::before {
    content: '📡';
    position: absolute;
    right: 2rem;
    top: 50%;
    transform: translateY(-50%);
    font-size: 5rem;
    opacity: 0.12;
}
.dashboard-title {
    font-family: 'Playfair Display', serif;
    font-size: 2rem;
    font-weight: 700;
    color: #ffffff;
    margin: 0 0 0.3rem;
    letter-spacing: -0.5px;
}
.dashboard-sub {
    color: #94b8c4;
    font-size: 0.9rem;
    font-weight: 300;
    margin: 0;
}

/* ── 메트릭 카드 ── */
.metric-row {
    display: flex;
    gap: 1rem;
    margin-bottom: 1.5rem;
}
.metric-card {
    flex: 1;
    background: #ffffff;
    border-radius: 12px;
    padding: 1.2rem 1.4rem;
    box-shadow: 0 2px 12px rgba(0,0,0,0.07);
    border-top: 4px solid #e0e0e0;
    text-align: center;
}
.metric-card.total  { border-top-color: #4a90d9; }
.metric-card.pos    { border-top-color: #27ae60; }
.metric-card.neg    { border-top-color: #e74c3c; }
.metric-card.neu    { border-top-color: #95a5a6; }
.metric-num  { font-size: 2rem; font-weight: 900; color: #1a1a2e; }
.metric-label{ font-size: 0.78rem; color: #888; margin-top: 0.1rem; }

/* ── 뉴스 카드 ── */
.news-card {
    background: #fff;
    border-radius: 10px;
    padding: 0.9rem 1.1rem;
    margin-bottom: 0.65rem;
    box-shadow: 0 1px 8px rgba(0,0,0,0.07);
    border-left: 5px solid #ccc;
    transition: transform 0.15s;
}
.news-card:hover { transform: translateX(3px); }
.news-card.pos   { border-left-color: #27ae60; background: #f0fff4; }
.news-card.neg   { border-left-color: #e74c3c; background: #fff5f5; }
.news-card.neu   { border-left-color: #95a5a6; background: #f8f9fa; }
.news-title  { font-size: 0.92rem; font-weight: 600; color: #1a1a2e; line-height: 1.45; }
.news-meta   { font-size: 0.74rem; color: #888; margin-top: 0.3rem; }
.news-link a { font-size: 0.74rem; color: #4a90d9; text-decoration: none; }

/* ── 태그 ── */
.tag-wrap { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-top: 0.5rem; }
.tag {
    display: inline-block;
    border-radius: 20px;
    padding: 0.25rem 0.8rem;
    font-size: 0.8rem;
    font-weight: 600;
    color: #fff;
}
.tag.pos { background: #27ae60; }
.tag.neg { background: #e74c3c; }

/* ── 섹션 헤더 ── */
.sec-header {
    font-size: 1.05rem;
    font-weight: 700;
    color: #1a1a2e;
    border-bottom: 2px solid #eee;
    padding-bottom: 0.4rem;
    margin: 1.2rem 0 0.9rem;
    display: flex;
    align-items: center;
    gap: 0.4rem;
}

/* ── 요약 배너 ── */
.summary-box {
    background: linear-gradient(135deg, #e8f4fd, #d6eaf8);
    border-left: 5px solid #4a90d9;
    border-radius: 10px;
    padding: 1rem 1.3rem;
    margin-bottom: 1.2rem;
    font-size: 0.92rem;
    color: #1a1a2e;
}

/* ── Streamlit 기본 스타일 오버라이드 ── */
section[data-testid="stSidebar"] { background: #f7f9fc; }
div[data-testid="metric-container"] { display: none; }
.stButton > button {
    background: linear-gradient(135deg, #0f2027, #2c5364) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 700 !important;
    padding: 0.6rem 1rem !important;
}
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# RSS 피드 설정 (API 키 불필요)
# ══════════════════════════════════════════════════════════════════════════════
RSS_SOURCES = {
    # 영문 미디어
    "The Guardian 🇬🇧": [
        "https://www.theguardian.com/world/rss",
        "https://www.theguardian.com/environment/rss",
        "https://www.theguardian.com/science/rss",
        "https://www.theguardian.com/technology/rss",
    ],
    "BBC News 🇬🇧": [
        "https://feeds.bbci.co.uk/news/world/rss.xml",
        "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
        "https://feeds.bbci.co.uk/news/technology/rss.xml",
        "https://feeds.bbci.co.uk/news/health/rss.xml",
    ],
    "Al Jazeera 🌍": [
        "https://www.aljazeera.com/xml/rss/all.xml",
    ],
    "Reuters 🌐": [
        "https://feeds.reuters.com/reuters/topNews",
        "https://feeds.reuters.com/reuters/worldNews",
        "https://feeds.reuters.com/reuters/scienceNews",
    ],
    # 한국 미디어
    "연합뉴스 🇰🇷": [
        "https://www.yna.co.kr/rss/news.xml",
        "https://www.yna.co.kr/rss/international.xml",
    ],
    "MBC 뉴스 🇰🇷": [
        "https://imnews.imbc.com/rss/news/news_00.xml",
        "https://imnews.imbc.com/rss/news/news_03.xml",  # 국제
    ],
    "경향신문 🇰🇷": [
        "https://www.khan.co.kr/rss/rssdata/total_news.xml",
    ],
    "동아일보 🇰🇷": [
        "https://rss.donga.com/total.xml",
        "https://rss.donga.com/international.xml",
    ],
    "한국경제 🇰🇷": [
        "https://rss.hankyung.com/economy.xml",
        "https://rss.hankyung.com/politics.xml",
    ],
    "매일경제 🇰🇷": [
        "https://file.mk.co.kr/news/rss/rss_30000001.xml",
        "https://file.mk.co.kr/news/rss/rss_40300001.xml",
    ],
}

# ══════════════════════════════════════════════════════════════════════════════
# 감성 사전 (API 없이 자체 분석)
# ══════════════════════════════════════════════════════════════════════════════
POS_WORDS_EN = [
    "hope","hopeful","progress","improve","solution","achieve","success","recovery",
    "grow","advance","innovate","protect","save","support","discover","breakthrough",
    "promise","opportunity","benefit","boost","collaborate","peace","clean","green",
    "safe","secure","heal","recover","expand","win","launch","develop","create","rise",
    "pledge","agree","deal","fund","invest","reduce","sustain","renewable","restore",
]
NEG_WORDS_EN = [
    "crisis","disaster","threat","warn","risk","danger","fail","loss","damage",
    "destroy","collapse","fear","concern","alarm","urgent","critical","severe",
    "extreme","deadly","harm","pollute","flood","drought","fire","storm","conflict",
    "protest","ban","cut","deny","refuse","block","delay","reject","worsen","surge",
    "spike","outbreak","kill","die","death","tragedy","catastrophe","emergency",
    "violence","attack","shortage","poverty","inequality",
]
POS_WORDS_KO = [
    "희망","성과","개선","해결","성공","회복","발전","혁신","보호","지원","발견","돌파",
    "약속","기회","혜택","증진","협력","평화","친환경","안전","치유","성장","확장","승리",
    "출시","개발","창출","상승","합의","투자","감소","지속가능","복원","달성","긍정","기대",
]
NEG_WORDS_KO = [
    "위기","재난","위협","경고","위험","실패","손실","피해","파괴","붕괴","공포","우려",
    "경보","긴급","심각","극심","치명","오염","홍수","가뭄","화재","폭풍","갈등","시위",
    "금지","삭감","거부","차단","지연","거절","악화","급증","발생","사망","비극","재앙",
    "비상","폭력","공격","부족","빈곤","불평등","부정","의혹","규탄","사퇴","취소",
]

def score_text(text: str) -> tuple[int, int]:
    """(긍정 점수, 부정 점수) 반환"""
    t = text.lower()
    pos = sum(1 for w in POS_WORDS_EN if w in t)
    neg = sum(1 for w in NEG_WORDS_EN if w in t)
    pos += sum(1 for w in POS_WORDS_KO if w in t)
    neg += sum(1 for w in NEG_WORDS_KO if w in t)
    return pos, neg

def classify(pos: int, neg: int) -> str:
    if pos == 0 and neg == 0:
        return "neutral"
    if pos > neg:
        return "positive"
    if neg > pos:
        return "negative"
    return "neutral"

def extract_keywords(articles: list, sentiment: str, top_n: int = 8) -> list:
    """감성별 연관어 추출"""
    word_list = POS_WORDS_EN + POS_WORDS_KO if sentiment == "positive" else NEG_WORDS_EN + NEG_WORDS_KO
    count = {}
    for a in articles:
        if a["sentiment"] != sentiment:
            continue
        combined = (a["title"] + " " + a.get("summary", "")).lower()
        for w in word_list:
            if w in combined:
                count[w] = count.get(w, 0) + 1
    sorted_words = sorted(count.items(), key=lambda x: -x[1])
    return [w for w, c in sorted_words[:top_n] if c > 0]

# ══════════════════════════════════════════════════════════════════════════════
# RSS 수집 함수
# ══════════════════════════════════════════════════════════════════════════════
@st.cache_data(ttl=600)  # 10분 캐시 (같은 쿼리 재실행 방지)
def fetch_rss(source_name: str, query: str, max_items: int = 30) -> list:
    """RSS 피드를 파싱해 키워드가 포함된 기사를 반환합니다."""
    urls = RSS_SOURCES.get(source_name, [])
    results = []
    keywords = [k.strip().lower() for k in query.split() if k.strip()]

    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; RSSReader/1.0)"
    }

    for url in urls:
        try:
            resp = requests.get(url, headers=headers, timeout=8)
            feed = feedparser.parse(resp.content)
            for entry in feed.entries:
                title = entry.get("title", "").strip()
                summary = re.sub(r"<[^>]+>", "", entry.get("summary", "")).strip()
                link = entry.get("link", "")
                pub_date = entry.get("published", "")

                # 키워드 필터링 (제목 또는 요약에 포함)
                combined = (title + " " + summary).lower()
                if not any(kw in combined for kw in keywords):
                    continue

                if not title or len(title) < 5:
                    continue

                pos_score, neg_score = score_text(title + " " + summary)
                sentiment = classify(pos_score, neg_score)

                results.append({
                    "source": source_name,
                    "title": title,
                    "summary": summary[:200] if summary else "",
                    "link": link,
                    "date": pub_date,
                    "sentiment": sentiment,
                    "pos_score": pos_score,
                    "neg_score": neg_score,
                })

                if len(results) >= max_items:
                    break
        except Exception:
            pass

    return results


# ══════════════════════════════════════════════════════════════════════════════
# 차트 함수
# ══════════════════════════════════════════════════════════════════════════════
def donut_chart(n_pos, n_neg, n_neu):
    fig = go.Figure(go.Pie(
        labels=["긍정 😊", "부정 😟", "중립 😐"],
        values=[n_pos, n_neg, n_neu],
        hole=0.58,
        marker_colors=["#27ae60", "#e74c3c", "#bdc3c7"],
        textinfo="label+percent",
        textfont_size=12,
        pull=[0.03, 0.03, 0],
    ))
    fig.update_layout(
        showlegend=False,
        margin=dict(t=5, b=5, l=5, r=5),
        height=240,
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig

def bar_chart(n_pos, n_neg, n_neu):
    fig = go.Figure([
        go.Bar(name="긍정 😊", x=["감성 분포"], y=[n_pos],
               marker_color="#27ae60", width=0.3),
        go.Bar(name="부정 😟", x=["감성 분포"], y=[n_neg],
               marker_color="#e74c3c", width=0.3),
        go.Bar(name="중립 😐", x=["감성 분포"], y=[n_neu],
               marker_color="#bdc3c7", width=0.3),
    ])
    fig.update_layout(
        barmode="group",
        height=240,
        margin=dict(t=5, b=5, l=10, r=10),
        paper_bgcolor="rgba(0,0,0,0)",
        yaxis_title="기사 수",
        legend=dict(orientation="h", y=1.12, font_size=11),
        showlegend=True,
    )
    return fig

def source_chart(articles):
    source_data = {}
    for a in articles:
        s = a["source"]
        if s not in source_data:
            source_data[s] = {"pos": 0, "neg": 0, "neu": 0}
        source_data[s][{"positive": "pos", "negative": "neg", "neutral": "neu"}[a["sentiment"]]] += 1

    sources = list(source_data.keys())
    short = [s.split()[0] for s in sources]  # 이모지 제거한 짧은 이름

    fig = go.Figure([
        go.Bar(name="긍정", x=short, y=[source_data[s]["pos"] for s in sources],
               marker_color="#27ae60"),
        go.Bar(name="부정", x=short, y=[source_data[s]["neg"] for s in sources],
               marker_color="#e74c3c"),
        go.Bar(name="중립", x=short, y=[source_data[s]["neu"] for s in sources],
               marker_color="#bdc3c7"),
    ])
    fig.update_layout(
        barmode="stack",
        height=260,
        margin=dict(t=5, b=5, l=10, r=10),
        paper_bgcolor="rgba(0,0,0,0)",
        yaxis_title="기사 수",
        legend=dict(orientation="h", y=1.1, font_size=11),
        xaxis_tickfont_size=11,
    )
    return fig

def trend_chart(articles):
    """날짜별 감성 추이 차트"""
    from collections import defaultdict
    daily = defaultdict(lambda: {"pos": 0, "neg": 0, "neu": 0})
    for a in articles:
        raw = a.get("date", "")
        if not raw:
            continue
        try:
            # RFC 2822 형식 파싱
            import email.utils
            parsed = email.utils.parsedate(raw)
            if parsed:
                day = f"{parsed[0]}-{parsed[1]:02d}-{parsed[2]:02d}"
                daily[day][{"positive":"pos","negative":"neg","neutral":"neu"}[a["sentiment"]]] += 1
        except Exception:
            pass

    if not daily:
        return None

    days = sorted(daily.keys())
    fig = go.Figure([
        go.Scatter(x=days, y=[daily[d]["pos"] for d in days], name="긍정",
                   line=dict(color="#27ae60", width=2.5), mode="lines+markers"),
        go.Scatter(x=days, y=[daily[d]["neg"] for d in days], name="부정",
                   line=dict(color="#e74c3c", width=2.5), mode="lines+markers"),
    ])
    fig.update_layout(
        height=220,
        margin=dict(t=5, b=5, l=10, r=10),
        paper_bgcolor="rgba(0,0,0,0)",
        yaxis_title="기사 수",
        legend=dict(orientation="h", y=1.12, font_size=11),
        xaxis_tickfont_size=10,
    )
    return fig


# ══════════════════════════════════════════════════════════════════════════════
# 메인 UI
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<div class="dashboard-header">
  <div class="dashboard-title">뉴스 감성 분석 대시보드</div>
  <div class="dashboard-sub">RSS 피드 기반 · API 키 불필요 · 실시간 키워드 감성 분석</div>
</div>
""", unsafe_allow_html=True)

# ── 사이드바 ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🔍 검색 설정")

    query = st.text_input(
        "키워드 입력",
        placeholder="예) climate change, 기후변화, AI, 반도체",
        help="영어 또는 한국어 키워드를 입력하세요. 여러 단어 입력 시 OR 조건으로 검색됩니다.",
    )

    st.markdown("#### 📡 미디어 선택")
    col_a, col_b = st.columns(2)
    selected = []
    sources_list = list(RSS_SOURCES.keys())
    mid = len(sources_list) // 2
    with col_a:
        for s in sources_list[:mid]:
            default = s in ["The Guardian 🇬🇧", "BBC News 🇬🇧", "연합뉴스 🇰🇷"]
            if st.checkbox(s, value=default, key=s):
                selected.append(s)
    with col_b:
        for s in sources_list[mid:]:
            default = s in ["경향신문 🇰🇷"]
            if st.checkbox(s, value=default, key=s):
                selected.append(s)

    max_per = st.slider("미디어당 최대 기사 수", 5, 30, 15)
    run = st.button("🚀 분석 시작", use_container_width=True, type="primary")

    st.markdown("---")
    st.markdown("""
**📌 사용 안내**
1. 키워드를 입력하세요
2. 분석할 미디어를 선택하세요
3. '분석 시작' 버튼을 누르세요

**⚙️ 작동 방식**
- RSS 피드에서 직접 뉴스를 가져옵니다
- 감성어 사전으로 긍정/부정을 판단합니다
- 인터넷 연결만 있으면 됩니다!
""")

# ── 분석 실행 ─────────────────────────────────────────────────────────────────
if run:
    if not query.strip():
        st.error("❗ 키워드를 입력해주세요.")
        st.stop()
    if not selected:
        st.error("❗ 미디어를 1개 이상 선택해주세요.")
        st.stop()

    all_articles = []
    progress = st.progress(0, text="뉴스를 수집하는 중...")

    for i, src in enumerate(selected):
        progress.progress((i + 1) / len(selected), text=f"📡 {src} 수집 중...")
        articles = fetch_rss(src, query.strip(), max_per)
        all_articles.extend(articles)

    progress.empty()

    if not all_articles:
        st.warning("""
⚠️ 수집된 기사가 없습니다.

**해결 방법:**
- 키워드를 더 간단하게 바꿔보세요 (예: "기후" → "climate")
- 영문 미디어는 **영어 키워드**, 한국 미디어는 **한국어 키워드**를 사용하세요
- 다른 미디어를 선택해보세요
""")
        st.stop()

    # 중복 제거
    seen = set()
    unique = []
    for a in all_articles:
        if a["title"] not in seen:
            seen.add(a["title"])
            unique.append(a)
    all_articles = unique

    pos_arts = [a for a in all_articles if a["sentiment"] == "positive"]
    neg_arts = [a for a in all_articles if a["sentiment"] == "negative"]
    neu_arts = [a for a in all_articles if a["sentiment"] == "neutral"]
    n_pos, n_neg, n_neu = len(pos_arts), len(neg_arts), len(neu_arts)
    total = len(all_articles)

    # ── 요약 배너 ─────────────────────────────────────────────────────────────
    dominant = "긍정적" if n_pos > n_neg else ("부정적" if n_neg > n_pos else "중립적")
    ratio_pos = n_pos / total * 100 if total else 0
    ratio_neg = n_neg / total * 100 if total else 0

    st.markdown(f"""
<div class="summary-box">
💡 <b>"{query}"</b> 관련 기사 <b>{total}건</b>을 분석했습니다.
전반적으로 <b>{dominant}</b> 보도가 우세합니다.
(긍정 {ratio_pos:.0f}% · 부정 {ratio_neg:.0f}%)
</div>
""", unsafe_allow_html=True)

    # ── 통계 카드 ─────────────────────────────────────────────────────────────
    st.markdown(f"""
<div class="metric-row">
  <div class="metric-card total">
    <div class="metric-num">{total}</div>
    <div class="metric-label">📰 전체 기사</div>
  </div>
  <div class="metric-card pos">
    <div class="metric-num">{n_pos}</div>
    <div class="metric-label">😊 긍정 기사</div>
  </div>
  <div class="metric-card neg">
    <div class="metric-num">{n_neg}</div>
    <div class="metric-label">😟 부정 기사</div>
  </div>
  <div class="metric-card neu">
    <div class="metric-num">{n_neu}</div>
    <div class="metric-label">😐 중립 기사</div>
  </div>
</div>
""", unsafe_allow_html=True)

    # ── 차트 영역 ─────────────────────────────────────────────────────────────
    st.markdown('<div class="sec-header">📊 감성 분포 차트</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.caption("도넛 차트")
        st.plotly_chart(donut_chart(n_pos, n_neg, n_neu), use_container_width=True)
    with c2:
        st.caption("막대 비교")
        st.plotly_chart(bar_chart(n_pos, n_neg, n_neu), use_container_width=True)
    with c3:
        st.caption("미디어별 분포")
        st.plotly_chart(source_chart(all_articles), use_container_width=True)

    # 날짜 추이
    tf = trend_chart(all_articles)
    if tf:
        st.markdown('<div class="sec-header">📈 날짜별 감성 추이</div>', unsafe_allow_html=True)
        st.plotly_chart(tf, use_container_width=True)

    # ── 연관어 ────────────────────────────────────────────────────────────────
    st.markdown('<div class="sec-header">🏷️ 감성 연관어</div>', unsafe_allow_html=True)
    w1, w2 = st.columns(2)
    with w1:
        st.markdown("**😊 긍정 연관어**")
        pos_kw = extract_keywords(all_articles, "positive")
        if pos_kw:
            tags = "".join([f'<span class="tag pos">{w}</span>' for w in pos_kw])
            st.markdown(f'<div class="tag-wrap">{tags}</div>', unsafe_allow_html=True)
        else:
            st.caption("충분한 긍정 기사가 없습니다.")
    with w2:
        st.markdown("**😟 부정 연관어**")
        neg_kw = extract_keywords(all_articles, "negative")
        if neg_kw:
            tags = "".join([f'<span class="tag neg">{w}</span>' for w in neg_kw])
            st.markdown(f'<div class="tag-wrap">{tags}</div>', unsafe_allow_html=True)
        else:
            st.caption("충분한 부정 기사가 없습니다.")

    # ── 뉴스 카드 ─────────────────────────────────────────────────────────────
    st.markdown('<div class="sec-header">📰 뉴스 목록</div>', unsafe_allow_html=True)
    n1, n2 = st.columns(2)

    def render_card(art, css_cls, icon):
        link_html = f'<div class="news-link"><a href="{art["link"]}" target="_blank">🔗 원문 보기</a></div>' if art["link"] else ""
        summary_html = f'<div style="font-size:0.8rem;color:#555;margin-top:0.2rem">{art["summary"][:120]}…</div>' if art.get("summary") else ""
        return f"""
<div class="news-card {css_cls}">
  <div class="news-title">{icon} {art['title']}</div>
  {summary_html}
  <div class="news-meta">📡 {art['source']} · {art['date'][:16] if art.get('date') else ''}</div>
  {link_html}
</div>"""

    with n1:
        st.markdown("**😊 긍정 뉴스**")
        if pos_arts:
            for a in pos_arts[:12]:
                st.markdown(render_card(a, "pos", "✅"), unsafe_allow_html=True)
        else:
            st.info("긍정으로 분류된 기사가 없습니다.")

    with n2:
        st.markdown("**😟 부정 뉴스**")
        if neg_arts:
            for a in neg_arts[:12]:
                st.markdown(render_card(a, "neg", "⚠️"), unsafe_allow_html=True)
        else:
            st.info("부정으로 분류된 기사가 없습니다.")

    # ── 중립 기사 + 전체 목록 ─────────────────────────────────────────────────
    with st.expander(f"😐 중립 기사 보기 ({n_neu}건)"):
        for a in neu_arts[:10]:
            st.markdown(render_card(a, "neu", "ℹ️"), unsafe_allow_html=True)

    with st.expander(f"📋 전체 수집 기사 목록 ({total}건)"):
        for i, a in enumerate(all_articles):
            icon = {"positive": "😊", "negative": "😟", "neutral": "😐"}[a["sentiment"]]
            st.markdown(
                f"**{i+1}.** {icon} `{a['source']}` — {a['title']}"
                + (f" [[링크]]({a['link']})" if a["link"] else ""),
                unsafe_allow_html=False,
            )

elif not run:
    # 초기 화면 안내
    st.markdown("""
<div style="text-align:center; padding: 4rem 2rem; color: #888;">
  <div style="font-size:4rem; margin-bottom:1rem">🔍</div>
  <div style="font-size:1.1rem; font-weight:600; color:#444; margin-bottom:0.5rem">
    왼쪽에서 키워드와 미디어를 선택한 뒤<br><b>'분석 시작'</b>을 눌러보세요!
  </div>
  <div style="font-size:0.85rem; margin-top:1rem">
    예시 키워드: <code>climate change</code> · <code>기후변화</code> · <code>AI</code> ·
    <code>반도체</code> · <code>Ukraine</code> · <code>경제</code>
  </div>
</div>
""", unsafe_allow_html=True)
