"""공통 디자인: 팀 Shiny 앱(app_css)의 이화그린 디자인을 Streamlit으로 옮긴 것.

Shiny의 구성 요소와 이름을 맞췄다:
상단 GNB · hero(물결) · KPI 바 · 왼쪽 분석 조건(control panel) · 번호 단계 탭 ·
step-box / d2-panel / chart-card · 인사이트 박스 · def-box · 접는 상세(details) · 푸터.
"""
from contextlib import contextmanager

import streamlit as st

# 이화그린 팔레트 (Shiny의 ewha 리스트 · CSS 변수와 같은 값)
G900, G800, G700, G600, G500 = "#00462A", "#07583A", "#0E6B47", "#177F57", "#2E9A6F"
G300, G200, G100, G50 = "#8CC5A9", "#BFDDCE", "#E1EFE7", "#F2F8F4"
INK, INK2, MUTED, LINE, BG = "#14241C", "#3F5148", "#6A7B72", "#DDE7E1", "#F4F8F5"
AMBER, AMBER_D, RED = "#C98A2E", "#9A5F0F", "#B3261E"
GRID = "#E6EEE9"
# Data 2 · PCA 그래프 색 (Shiny D2_GREEN / D2_ORANGE / D2_BLUE)
D2_GREEN, D2_ORANGE, D2_BLUE = "#177F57", "#D2691E", "#2F6F94"

# 이전 이름 호환
GREEN_DARK, GREEN, GREEN_MID, GREEN_LIGHT, GRAY = G900, G600, G300, G100, MUTED
MALE, FEMALE = D2_BLUE, D2_ORANGE

FONT = ("Pretendard Variable, Pretendard, -apple-system, BlinkMacSystemFont, Apple SD Gothic Neo, "
        "Malgun Gothic, Noto Sans KR, sans-serif")
PLOTLY_CONFIG = {"displayModeBar": False, "scrollZoom": False, "doubleClick": False, "responsive": True}

WAVE = ("<svg class='wave {cls}' viewBox='0 0 2880 120' preserveAspectRatio='none' aria-hidden='true'>"
        "<path d='M0,60 C180,20 540,100 720,60 C900,20 1260,100 1440,60 C1620,20 1980,100 2160,60 "
        "C2340,20 2700,100 2880,60 V120 H0 Z'/></svg>")
DROP = ("<svg viewBox='0 0 24 24' width='20' height='20' fill='none' stroke='#fff' stroke-width='2' "
        "stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'>"
        "<path d='M12 3.2C12 3.2 5.5 10.2 5.5 14.5a6.5 6.5 0 0 0 13 0C18.5 10.2 12 3.2 12 3.2z'/></svg>")

CSS = """
<style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css');
:root{
  --g900:#00462A; --g800:#07583A; --g700:#0E6B47; --g600:#177F57; --g500:#2E9A6F;
  --g300:#8CC5A9; --g200:#BFDDCE; --g100:#E1EFE7; --g50:#F2F8F4;
  --ink:#14241C; --ink2:#3F5148; --muted:#6A7B72; --line:#DDE7E1; --bg:#F4F8F5;
  --amber:#C98A2E; --amber-d:#9A5F0F; --amber-50:#FFF6E6; --amber-line:#F0DDB8;
  --ease:cubic-bezier(.2,.7,.2,1);
}
html, body, .stApp, .stMarkdown, button, input, textarea, select, [data-testid="stWidgetLabel"] p{
  font-family:'Pretendard Variable',Pretendard,-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR',sans-serif !important;
}
.stApp{background:var(--bg); color:var(--ink)}
.stMarkdown p, .stMarkdown li{font-size:15px; line-height:1.65; letter-spacing:-0.012em}
.stMarkdown p.help-block{font-size:13px; margin:12px 0 0 !important; line-height:1.7} .stMarkdown p.cp-sub{font-size:13px} .stMarkdown p.cp-hint{font-size:12.5px}
.stMarkdown p.d2-insight{font-size:16px; margin:10px 0 4px !important; line-height:1.65} .stMarkdown ul.expl li{font-size:14px} .stMarkdown .note-small{font-size:12.5px}
.stMarkdown .def-box p{font-size:14px} .stMarkdown .insight-row div{font-size:14px} .stMarkdown .lead-text{font-size:16px}
header[data-testid="stHeader"]{display:none}
[data-testid="stMain"]{overflow-x:hidden}
.block-container, [data-testid="stMainBlockContainer"]{max-width:1400px; padding:0 32px 0 !important}
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]{gap:0 !important}
.stElementContainer:has(style), [data-testid="stElementContainer"]:has(> div > div > style){display:none !important}
h1,h2,h3,h4,h5{color:var(--ink); letter-spacing:-0.025em}
[data-testid="stHeaderActionElements"], .stMarkdown h1 a, .stMarkdown h2 a, .stMarkdown h3 a, .stMarkdown h4 a, .stMarkdown h5 a{display:none !important}
.stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4, .stMarkdown h5{scroll-margin-top:0}
b,strong{font-weight:700}
.stMarkdown a{color:var(--g700)}
@keyframes rise{from{opacity:0; transform:translateY(18px)} to{opacity:1; transform:none}}
@keyframes wave{from{transform:translateX(0)} to{transform:translateX(-50%)}}

/* ---------- 상단 GNB ---------- */
.st-key-gnb{
  width:100vw !important; max-width:100vw !important;
  position:sticky; top:0; z-index:1030; height:72px; flex-direction:row !important; align-items:center;
  margin:0 calc(50% - 50vw); padding:0 max(32px, calc(50vw - 668px)) !important;
  background:rgba(255,255,255,.92); -webkit-backdrop-filter:saturate(1.4) blur(12px); backdrop-filter:saturate(1.4) blur(12px);
  border-bottom:1px solid var(--line); gap:28px !important;
}
.st-key-gnb > div{width:auto !important; flex:0 0 auto}
.brand{display:flex; align-items:center; gap:12px; color:var(--g900); font-weight:800; font-size:19px; letter-spacing:-0.035em; line-height:1.1}
.brand-mark{width:38px; height:38px; border-radius:12px; display:grid; place-items:center; flex:0 0 38px;
  background:linear-gradient(145deg,var(--g600),var(--g900)); box-shadow:0 6px 14px -6px rgba(0,70,42,.7)}
.brand-text{display:flex; flex-direction:column}
.brand-text small{font-size:11.5px; font-weight:500; color:var(--muted); letter-spacing:-0.01em; margin-top:2px}
.st-key-gnb [data-testid="stRadio"] [data-testid="stWidgetLabel"]{display:none}
.st-key-gnb [role="radiogroup"]{gap:0 !important; flex-wrap:nowrap}
.st-key-gnb [role="radiogroup"] label[data-testid="stRadioOption"]{
  height:72px; padding:0 20px !important; margin:0 !important; position:relative; display:flex; align-items:center; cursor:pointer;
}
.st-key-gnb [role="radiogroup"] label[data-testid="stRadioOption"] > div > div:first-child{display:none}
.st-key-gnb [role="radiogroup"] label[data-testid="stRadioOption"] p{font-size:15px !important; font-weight:600; color:var(--ink2); transition:color .25s; white-space:nowrap}
.st-key-gnb [role="radiogroup"] label[data-testid="stRadioOption"]::after{
  content:''; position:absolute; left:20px; right:20px; bottom:0; height:3px; border-radius:3px 3px 0 0;
  background:var(--g900); transform:scaleX(0); transform-origin:left; transition:transform .4s var(--ease);
}
.st-key-gnb [role="radiogroup"] label[data-testid="stRadioOption"]:hover p, .st-key-gnb [role="radiogroup"] label[data-selected="true"] p{color:var(--g900)}
.st-key-gnb [role="radiogroup"] label[data-testid="stRadioOption"]:hover::after, .st-key-gnb [role="radiogroup"] label[data-selected="true"]::after{transform:scaleX(1)}

/* ---------- 히어로 ---------- */
.hero{
  position:relative; overflow:hidden; color:#fff; padding:64px 0 148px; margin:0 calc(50% - 50vw);
  background:radial-gradient(900px 420px at 88% -10%, rgba(140,197,169,.30), transparent 60%),
             linear-gradient(135deg,#002E1B 0%,#00462A 48%,#0C6A46 100%);
}
.hero .wrap{position:relative; z-index:3; text-align:center; max-width:1400px; margin:0 auto; padding:0 32px}
.hero .rise{animation:rise .8s var(--ease) both; animation-delay:var(--d,0s)}
.hero-pill{display:inline-block; padding:6px 14px; border-radius:999px; font-size:13px; font-weight:600;
  background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.22); letter-spacing:-0.01em}
.hero h1{margin:18px auto 14px; color:#fff !important; font-weight:700; letter-spacing:-0.04em; line-height:1.25;
  font-size:clamp(26px,3.4vw,42px); max-width:860px; word-break:keep-all; text-wrap:balance; padding:0}
.hero .lead-text{max-width:800px; margin:0 auto 34px; font-size:16px; color:rgba(255,255,255,.84); word-break:keep-all; text-wrap:balance; line-height:1.65}
.flow{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px; max-width:1100px; margin:0 auto}
.flow.five{display:flex; flex-wrap:wrap; justify-content:center; max-width:1240px}
.flow.five .flow-item{flex:1 1 200px; max-width:248px}
a.flow-item, a.flow-item:hover{text-decoration:none !important}
.flow-item{
  text-align:center; color:#fff !important; background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.2);
  border-radius:14px; padding:22px 20px; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:4px;
  transition:background .25s, transform .3s var(--ease), border-color .25s; cursor:pointer;
}
.flow-item:hover{background:rgba(255,255,255,.17); transform:translateY(-3px); border-color:rgba(255,255,255,.42)}
.flow-no{margin-bottom:8px; width:34px; height:34px; border-radius:50%; background:#fff; color:var(--g900);
  font-weight:800; display:grid; place-items:center; transition:transform .3s var(--ease)}
.flow-item:hover .flow-no{transform:scale(1.1)}
.flow-title{font-weight:700; font-size:15.5px; line-height:1.35}
.flow-desc{font-size:13px; color:rgba(255,255,255,.75); line-height:1.4; word-break:keep-all}
.wave{position:absolute; left:0; bottom:-1px; width:200%; height:96px; z-index:1; pointer-events:none}
.wave.back{height:124px; animation:wave 30s linear infinite}
.wave.back path{fill:rgba(255,255,255,.10)}
.wave.front{animation:wave 19s linear infinite reverse}
.wave.front path{fill:var(--bg)}

/* ---------- KPI 바 ---------- */
.kpi-wrap{margin-top:-88px; position:relative; z-index:5}
.kpi-strip{display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); background:#fff; border:1px solid var(--line);
  border-radius:20px; overflow:hidden; box-shadow:0 26px 50px -26px rgba(0,50,30,.5), 0 2px 6px rgba(0,40,24,.06)}
.kpi{padding:22px 26px; position:relative}
.kpi + .kpi::before{content:''; position:absolute; left:0; top:22px; bottom:22px; width:1px; background:var(--line)}
.kpi-label{font-size:13px; font-weight:600; color:var(--muted)}
.kpi-value{margin-top:6px; font-size:32px; font-weight:700; letter-spacing:-0.03em; line-height:1.1; color:var(--g900); font-variant-numeric:tabular-nums}
.kpi-pre,.kpi-unit{font-size:15px; font-weight:600; color:var(--ink2); letter-spacing:-0.01em}
.kpi-pre{margin-right:6px} .kpi-unit{margin-left:4px}
.kpi-text{font-size:22px; font-weight:700; letter-spacing:-0.025em; line-height:1.35; color:var(--g900)}
.kpi-sub{margin-top:6px; font-size:12.5px; color:var(--muted)}

/* ---------- 본문 레이아웃 ---------- */
.st-key-shell{margin-top:36px; padding-bottom:64px}
[data-testid="stColumn"]:has(> div > div > .st-key-cp), [data-testid="stColumn"]:has(.st-key-cp){position:sticky; top:96px; align-self:flex-start}
.st-key-cp{
  background:#fff; border:1px solid var(--line); border-radius:20px; padding:24px 22px 20px !important;
  box-shadow:0 1px 2px rgba(0,40,24,.04), 0 16px 36px -24px rgba(0,40,24,.25); gap:0 !important;
}
.cp-title{font-size:18px !important; line-height:1.4 !important; padding:0 !important; margin:0; font-size:18px; font-weight:700; letter-spacing:-0.03em; color:var(--ink)}
.cp-sub{margin:4px 0 0; font-size:13px; color:var(--muted); line-height:1.5}
.cp-group{margin-top:20px; padding-top:20px; border-top:1px solid var(--line)}
.cp-group h4{font-size:14px !important; line-height:1.4 !important; padding:0 !important; margin:0 0 14px; font-size:14px; font-weight:700; color:var(--g900); line-height:1.45; padding:0}
.cp-hint{margin:8px 0 0; font-size:12.5px; color:var(--muted); line-height:1.6}
.st-key-cp [data-testid="stWidgetLabel"] p{font-size:13.5px !important; font-weight:500; color:var(--ink2); line-height:1.45}
.st-key-cp .stButton button{width:100%; margin-top:8px; padding:10px 14px; border-radius:12px; font-weight:600; font-size:13.5px;
  color:var(--g900); background:var(--g50); border:1px solid var(--g100)}
.st-key-cp .stButton button:hover{background:var(--g100); border-color:var(--g200); color:var(--g900)}

/* 슬라이더 */
[data-testid="stSlider"] [data-baseweb="slider"] [role="slider"]{
  width:20px; height:20px; border:3px solid var(--g900); background:#fff; box-shadow:0 3px 8px rgba(0,70,42,.35)}
[data-testid="stSliderThumbValue"]{background:var(--g900); border-radius:7px; padding:0 8px} [data-testid="stSliderThumbValue"] p{color:#fff !important; font-size:12px !important; font-weight:600}
[data-testid="stSliderTickBar"] div{color:var(--muted); font-size:11.5px}

/* ---------- 번호 단계 탭 ---------- */
.st-key-steps{margin:0 0 24px}
.st-key-steps [data-testid="stWidgetLabel"]{display:none}
.st-key-steps [role="radiogroup"]{display:flex; flex-wrap:nowrap; gap:4px !important; border-bottom:1px solid var(--line);
  overflow-x:auto; scrollbar-width:none; counter-reset:step var(--start,0)}
.st-key-steps [role="radiogroup"] label[data-testid="stRadioOption"]{position:relative; padding:14px 20px !important; margin:0 !important; cursor:pointer;
  display:flex; align-items:center; gap:10px; white-space:nowrap; counter-increment:step; flex:0 0 auto}
.st-key-steps [role="radiogroup"] label[data-testid="stRadioOption"] > div > div:first-child{display:none}
.st-key-steps [role="radiogroup"] label[data-testid="stRadioOption"]::before{
  content:counter(step); width:26px; height:26px; border-radius:50%; display:grid; place-items:center; font-size:13px; font-weight:700;
  background:var(--g100); color:var(--g800); transition:background .3s, color .3s, transform .3s var(--ease); flex:0 0 26px;
}
.st-key-steps [role="radiogroup"] label[data-testid="stRadioOption"] p{font-size:14.5px !important; font-weight:600; color:var(--muted); transition:color .25s}
.st-key-steps [role="radiogroup"] label[data-testid="stRadioOption"]::after{content:''; position:absolute; left:12px; right:12px; bottom:0; height:3px; border-radius:3px 3px 0 0;
  background:var(--g900); transform:scaleX(0); transform-origin:left; transition:transform .4s var(--ease)}
.st-key-steps [role="radiogroup"] label[data-testid="stRadioOption"]:hover p, .st-key-steps [role="radiogroup"] label[data-selected="true"] p{color:var(--g900)}
.st-key-steps [role="radiogroup"] label[data-selected="true"]::after{transform:scaleX(1)}
.st-key-steps [role="radiogroup"] label[data-selected="true"]::before{background:var(--g900); color:#fff; transform:scale(1.08)}
.st-key-steps.from0 [role="radiogroup"]{counter-reset:step -1}

/* ---------- 카드 / 박스 ---------- */
[class*="st-key-stepbox"]{background:#fff; border:1px solid var(--line); border-radius:20px; padding:30px 32px 28px !important;
  box-shadow:0 1px 2px rgba(0,40,24,.04), 0 16px 36px -26px rgba(0,40,24,.25); animation:rise .45s var(--ease)}
[class*="st-key-panel"]{background:#fff; border:1px solid var(--line); border-radius:20px; padding:26px 28px !important; margin-bottom:18px;
  box-shadow:0 1px 2px rgba(0,40,24,.04), 0 16px 36px -26px rgba(0,40,24,.25); gap:0 !important}
[class*="st-key-panel"] [data-testid="stExpander"]{margin:16px 0}
[class*="st-key-panel"] [data-testid="stPlotlyChart"], [class*="st-key-panel"] [data-testid="stImage"]{margin:4px 0}
[data-testid="stMarkdownContainer"]:has(> p.txt-out, > p.d2-insight, > p.help-block, > ul.expl, > div.tbl-wrap){margin-bottom:0 !important}
.slider-ticks{display:flex; justify-content:space-between; margin:-14px 6px 4px; font-size:11px; color:var(--muted)}
.st-key-cp [data-testid="stSlider"]{margin-top:2px}
.cp-group h4{margin-bottom:14px !important}
.st-key-cp .stButton, .st-key-cp [data-testid="stButton"]{width:100%} .st-key-cp [data-testid="stWidgetLabel"]{margin-bottom:6px}
.stMarkdown p.txt-out{margin:10px 0 0 !important; font-size:14px; color:var(--ink2); line-height:1.65}
[class*="st-key-chartcard"]{border:1px solid var(--line); border-radius:14px; padding:16px 16px 8px !important; background:#fff; gap:.4rem !important}
.step-title{font-size:22px !important; line-height:1.4 !important; padding:0 !important; margin:0 0 14px !important; font-size:22px; font-weight:700; letter-spacing:-0.035em; line-height:1.35; color:var(--g900); padding:0}
.sub-title{font-size:15px !important; line-height:1.4 !important; padding:0 !important; margin:0 0 6px !important; font-size:15px; font-weight:700; letter-spacing:-0.02em; color:var(--ink); padding:0}
.panel-title{font-size:16px !important; line-height:1.4 !important; padding:0 !important; margin:0 0 14px !important; font-size:16px; font-weight:700; letter-spacing:-0.02em; color:var(--ink); padding:0}
.lead-line{margin:0 0 6px; color:var(--ink2)}
.d2-why{margin:0 0 20px}
.d2-why h3{font-size:22px !important; line-height:1.4 !important; padding:0 !important; margin:0 0 6px; font-size:22px; font-weight:700; letter-spacing:-0.035em; line-height:1.35; color:var(--g900); padding:0}
.d2-why p{margin:0; color:var(--ink2)}
.help-block{display:block; margin:4px 0 0; font-size:13px; line-height:1.7; color:var(--muted)}
.d2-insight{font-size:16px; font-weight:600; color:#00462A; margin:10px 0 4px; line-height:1.7}
.def-box{background:var(--g50); border:1px solid var(--g100); border-radius:14px; padding:18px 20px; font-size:14px; line-height:1.7; height:100%; color:var(--ink2)}
.def-box h5{font-size:15px !important; line-height:1.4 !important; padding:0 !important; margin:0 0 8px; font-size:15px; font-weight:700; color:var(--g900); padding:0}
.def-box.warm{background:var(--amber-50); border-color:var(--amber-line)}
.def-box.warm h5{color:var(--amber-d)}
.formula-tag{display:inline-block; background:var(--g100); color:var(--g900); font-weight:600; font-size:13px; padding:8px 12px; border-radius:10px; margin-top:8px; line-height:1.5}
.formula-tag.warm{background:#FBE9C6; color:var(--amber-d)}
.fraction-box{display:flex; align-items:center; flex-wrap:wrap; gap:8px; width:100%; background:var(--g50); border:1px solid var(--g100);
  border-radius:14px; padding:14px 18px; margin:6px 0 10px; font-size:13px; font-weight:600; color:var(--g800); line-height:1.5}
.fraction-box.warm{background:var(--amber-50); border-color:var(--amber-line); color:var(--amber-d)}
.fraction-box .fb-note{width:100%; margin-bottom:2px; font-size:12px; font-weight:600; color:var(--muted)}
.fraction-box .fb-foot{width:100%; margin-top:2px; font-size:12px; font-weight:400; color:var(--muted)}
.fraction{display:inline-flex; flex-direction:column; align-items:center; text-align:center}
.fraction .num{border-bottom:1.5px solid currentColor; padding:0 6px 3px}
.fraction .den{padding:3px 6px 0}
.grid-2{display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:18px}
.link-sentence{display:flex; gap:10px; align-items:flex-start; background:var(--amber-50); border:1px solid var(--amber-line);
  color:#6B4410; border-radius:12px; padding:12px 16px; margin:0 0 8px; font-size:13.5px; line-height:1.6}
.link-sentence::before{content:''; flex:0 0 8px; height:8px; margin-top:.55em; border-radius:50%; background:var(--amber)}
.note-small{font-size:12.5px; color:var(--muted); line-height:1.65; margin-top:4px}
.insight-callout{margin-top:12px; background:var(--g50); border:1px solid var(--g100); border-radius:16px; padding:20px 24px 16px}
.insight-title{display:block; margin-bottom:10px; font-size:15.5px; font-weight:700; color:var(--g900); letter-spacing:-0.02em}
.insight-row{display:flex; gap:12px; padding:5px 0; font-size:14px; line-height:1.75; color:var(--ink2); animation:rise .55s var(--ease) both; animation-delay:calc(var(--i,0) * 70ms)}
.insight-row b{color:var(--ink)}
.insight-dot{flex:0 0 7px; height:7px; margin-top:.78em; border-radius:50%; background:var(--g600)}
.insight-next{margin-top:12px; padding-top:12px; border-top:1px dashed var(--g200); font-size:14px; color:var(--g800)}
ul.expl{margin:12px 0 0; font-size:14px; padding-left:20px; color:var(--ink2)}
ul.expl li{margin-bottom:6px; color:var(--ink2)}
.dim-row{display:flex; gap:8px; flex-wrap:wrap; margin-bottom:6px}
.dim-chip{display:inline-block; padding:3px 11px; border-radius:999px; font-size:12.5px; color:var(--ink2); background:var(--g50); border:1px solid var(--g100)}
.dim-chip b{color:var(--g900)}
.pill{display:inline-block; padding:3px 10px; border-radius:999px; font-size:12.5px; font-weight:600; white-space:nowrap}
.pill-low{background:#FDEBE9; color:#A3231B}
.pill-ok{background:var(--g100); color:var(--g800)}
.hl{background:#FFE58A; padding:2px 6px; border-radius:4px; font-weight:700}

/* 표 (Shiny renderTable 모양) */
.tbl-wrap{overflow-x:auto; margin:8px 0}
table.ewha{width:100%; border-collapse:separate; border-spacing:0; border:1px solid var(--line); border-radius:12px; overflow:hidden; font-size:13.5px}
table.ewha.compact{width:auto} table.ewha.compact tbody tr:nth-child(even) td{background:#fff}
table.ewha th, table.ewha td{border-left:0 !important; border-right:0 !important; border-bottom:0}
table.ewha th{background:var(--g50); color:var(--g900); font-weight:700; font-size:13px; white-space:nowrap; padding:10px 12px; border-bottom:1px solid var(--g100); text-align:center}
table.ewha td{padding:10px 12px; border-top:1px solid #EEF3F0; font-variant-numeric:tabular-nums; background:#fff; text-align:center; color:var(--ink)}
table.ewha tbody tr:first-child td{border-top:0}
table.ewha tbody tr:nth-child(even) td{background:#FAFCFB}
table.ewha tbody tr:hover td{background:var(--g50)}

/* 접는 상세 (d2-details) */
[data-testid="stExpander"] details{border:1px solid var(--g100) !important; border-radius:14px !important; background:var(--g50)}
[data-testid="stExpander"] summary{padding:13px 18px; border-radius:14px}
[data-testid="stExpander"] summary p{font-weight:600; font-size:14px !important; color:var(--g900)}
[data-testid="stExpander"] summary:hover{background:var(--g100)}
[data-testid="stExpander"] [data-testid="stExpanderDetails"]{padding:4px 20px 18px}

/* 입력 (pill 라디오 · 선택 상자) */
.pills [role="radiogroup"]{gap:8px !important; flex-wrap:wrap}
.st-key-pills [role="radiogroup"], [class*="st-key-pill"] [role="radiogroup"]{gap:8px !important; flex-wrap:wrap}
[class*="st-key-pill"] [role="radiogroup"] label[data-testid="stRadioOption"]{margin:0 !important; padding:7px 16px !important; border:1px solid var(--g200); border-radius:999px; background:#fff; cursor:pointer}
[class*="st-key-pill"] [role="radiogroup"] label[data-testid="stRadioOption"] > div > div:first-child{display:none}
[class*="st-key-pill"] [role="radiogroup"] label[data-testid="stRadioOption"] p{font-size:13.5px !important; font-weight:500; color:var(--ink2)}
[class*="st-key-pill"] [role="radiogroup"] label[data-testid="stRadioOption"]:hover{background:var(--g50)}
[class*="st-key-pill"] [role="radiogroup"] label[data-selected="true"]{background:var(--g900); border-color:var(--g900)}
[class*="st-key-pill"] [role="radiogroup"] label[data-selected="true"] p{color:#fff}
[data-baseweb="select"] > div, [data-testid="stNumberInputContainer"]{border-radius:12px !important; border-color:var(--line) !important; background:#fff !important}
.stButton button{border-radius:999px; border:1px solid var(--g200); color:var(--g900); background:#fff; font-weight:600; font-size:13px}
.stButton button:hover{background:var(--g50); border-color:var(--g300); color:var(--g900)}

/* AI 탭 */
.ai-quote{margin:0; padding:20px 24px; border-left:4px solid var(--g900); border-radius:0 14px 14px 0; background:var(--g50);
  font-size:16px; line-height:1.85; font-style:italic; color:var(--ink)}
.ai-sign{display:flex; flex-wrap:wrap; align-items:center; gap:8px 10px; margin-top:16px}
.ai-sign-label{font-size:13px; font-weight:600; color:var(--muted); margin-right:4px}
.ai-sign-name{padding:5px 14px; border-radius:999px; background:#fff; border:1px solid var(--g200); font-size:14px; font-weight:600;
  color:var(--g900); font-style:italic; font-family:Georgia,'Times New Roman',serif}
.member-card{background:#fff; border:1px solid var(--line); border-radius:20px; padding:24px 28px 28px; margin-bottom:22px;
  box-shadow:0 1px 2px rgba(0,40,24,.04), 0 16px 36px -26px rgba(0,40,24,.28); animation:rise .55s var(--ease) both}
.member-top{display:flex; align-items:center; gap:14px; padding-bottom:18px; margin-bottom:20px; border-bottom:1px solid var(--line)}
.member-name{font-size:20px; font-weight:700; letter-spacing:-0.03em; color:var(--ink)}
.avatar{width:46px; height:46px; border-radius:50%; display:grid; place-items:center; font-weight:700; font-size:18px; color:var(--g900); background:var(--g100)}
.member-sec{margin-bottom:22px} .member-sec:last-child{margin-bottom:0}
.member-sec h5{font-size:15px !important; line-height:1.4 !important; padding:0 !important; margin:0 0 10px; font-size:15px; font-weight:700; letter-spacing:-0.02em; color:var(--g900); padding:0}
.member-sec h5 .en{margin-left:10px; font-size:12.5px; font-weight:500; color:var(--muted)}
.ai-text p{margin:0 0 10px; line-height:1.8; color:var(--ink2); font-size:15px}
.ai-text code, .stMarkdown code{padding:1px 6px; border-radius:6px; background:var(--g50); color:var(--g800); font-size:.9em}

.card{background:#fff; border:1px solid var(--line); border-radius:20px; padding:24px 26px 20px; margin-bottom:18px;
  box-shadow:0 1px 2px rgba(0,40,24,.04), 0 16px 36px -26px rgba(0,40,24,.25)}
.card h3{font-size:20px !important; line-height:1.4 !important; padding:0 !important; font-size:20px; font-weight:700; color:var(--g900); margin:4px 0 10px; padding:0; letter-spacing:-0.03em}
.qnum{color:var(--g600); font-weight:700; font-size:13px}
.how{color:var(--muted); font-size:13.5px; line-height:1.65}

/* 푸터 */
.site-footer{border-top:1px solid var(--line); background:#fff; padding:28px 0; color:var(--muted); font-size:13px; line-height:1.7; margin:0 calc(50% - 50vw)}
.site-footer .wrap{display:flex; justify-content:space-between; gap:16px 40px; flex-wrap:wrap; max-width:1400px; margin:0 auto; padding:0 32px}
.site-footer strong{color:var(--g900)}

@media (max-width:1180px){ .grid-2{grid-template-columns:1fr} }
@media (max-width:860px){
  .hero{padding:44px 0 128px} .flow{grid-template-columns:1fr}
  .kpi-strip{grid-template-columns:repeat(2,minmax(0,1fr))} .kpi:nth-child(3)::before{display:none} .kpi:nth-child(n+3){border-top:1px solid var(--line)}
}
@media (prefers-reduced-motion:reduce){ *,*::before,*::after{animation-duration:.01ms !important; transition-duration:.01ms !important} }
</style>
"""


_COUNTER = {"n": 0}


def _key(prefix):
    """그 run 안에서 순서대로 붙는 고정 key (다시 그려도 같은 key → 입력값 유지)."""
    _COUNTER["n"] += 1
    return f"{prefix}_{_COUNTER['n']}"


def html(s):
    st.markdown(s, unsafe_allow_html=True)


def apply_css():
    _COUNTER["n"] = 0
    html("\n".join(line for line in CSS.splitlines() if line.strip()))


# ---------------------------------------------------------------- 상단 · hero · KPI
def gnb(team, sub, options, key="nav"):
    """Shiny navbarPage 상단 바: 로고 + 팀 이름 + 탭."""
    with st.container(key="gnb"):
        html(f"<div class='brand'><span class='brand-mark'>{DROP}</span>"
             f"<span class='brand-text'>{team}<small>{sub}</small></span></div>")
        return st.radio("탭", options, horizontal=True, key=key, label_visibility="collapsed")


def hero(pill, title, lead, flow=(), tab=None, five=False, step_offset=0):
    """flow: [(번호, 제목, 설명)]. tab을 주면 카드를 누를 때 해당 단계로 이동."""
    items = []
    for i, (no, t, d) in enumerate(flow):
        delay = 0.26 + (0.06 if five else 0.08) * i
        inner = f"<span class='flow-no'>{no}</span><span class='flow-title'>{t}</span><span class='flow-desc'>{d}</span>"
        if tab is not None:
            items.append(f"<a class='flow-item rise' style='--d:{delay:.2f}s' href='?tab={tab}&step={i + step_offset}' target='_self'>{inner}</a>")
        else:
            items.append(f"<div class='flow-item rise' style='--d:{delay:.2f}s'>{inner}</div>")
    flow_html = f"<div class='flow{' five' if five else ''}'>{''.join(items)}</div>" if items else ""
    html(f"<div class='hero'>{WAVE.format(cls='back')}{WAVE.format(cls='front')}<div class='wrap'>"
         f"<span class='hero-pill rise'>{pill}</span><h1 class='rise' style='--d:.08s'>{title}</h1>"
         f"<p class='lead-text rise' style='--d:.16s'>{lead}</p>{flow_html}</div></div>")


def kpi_strip(items):
    """items: dict(label, value, unit, sub, pre) 또는 dict(label, text, sub)."""
    cells = []
    for k in items:
        if "text" in k:
            val = f"<div class='kpi-value kpi-text'>{k['text']}</div>"
        else:
            pre = f"<span class='kpi-pre'>{k['pre']}</span>" if k.get("pre") else ""
            unit = f"<span class='kpi-unit'>{k['unit']}</span>" if k.get("unit") else ""
            val = f"<div class='kpi-value'>{pre}{k['value']}{unit}</div>"
        cells.append(f"<div class='kpi'><div class='kpi-label'>{k['label']}</div>{val}<div class='kpi-sub'>{k.get('sub', '')}</div></div>")
    html(f"<div class='kpi-wrap'><div class='kpi-strip'>{''.join(cells)}</div></div>")


def footer(team):
    html(f"<div class='site-footer'><div class='wrap'><div><strong>{team}</strong><br>&copy; 2026 {team}. All rights reserved.</div>"
         "<div>본 분석은 분석 지역 안에서의 상대 비교 결과이며,<br>개인의 탈수나 건강 위험도를 의미하지 않습니다.</div></div></div>")


# ---------------------------------------------------------------- 레이아웃
def shell(side=True):
    """본문 영역. side=True면 (왼쪽 분석 조건, 오른쪽 본문) 두 칸을 돌려준다."""
    box = st.container(key="shell")
    if not side:
        return box, None
    with box:
        left, right = st.columns([316, 1028], gap="medium")
    return left, right


@contextmanager
def control_panel(sub="선택한 탭에 해당하는 조건이 표시됩니다."):
    with st.container(key="cp"):
        html(f"<h3 class='cp-title'>분석 조건</h3><p class='cp-sub'>{sub}</p>")
        yield


def cp_group(title=None, hint=None):
    html(f"<div class='cp-group'>{f'<h4>{title}</h4>' if title else ''}{f'<p class=cp-hint>{hint}</p>' if hint else ''}</div>")


def steps(labels, key, start=1):
    """번호 단계 탭 (Shiny step_tab_title). 선택한 단계의 번호(0부터)를 돌려준다."""
    goto = st.session_state.get("goto")
    if goto and goto[0] == key and 0 <= goto[1] < len(labels):
        st.session_state[key] = labels[goto[1]]
        del st.session_state["goto"]
    with st.container(key="steps"):
        if start == 0:
            html("<style>.st-key-steps [role=radiogroup]{counter-reset:step -1 !important}</style>")
        choice = st.radio("단계", labels, horizontal=True, key=key, label_visibility="collapsed")
    return labels.index(choice)


@contextmanager
def step_box(title=None):
    with st.container(key=_key("stepbox")):
        if title:
            html(f"<h3 class='step-title'>{title}</h3>")
        yield


@contextmanager
def panel(title=None, note=None):
    """Shiny d2_panel: 흰 카드 + 제목(h4) + 아래 회색 설명."""
    with st.container(key=_key("panel")):
        if title:
            html(f"<h4 class='panel-title'>{title}</h4>")
        yield
        if note:
            html(f"<p class='help-block'>{note}</p>")


@contextmanager
def chart_card(title=None):
    with st.container(key=_key("chartcard")):
        if title:
            html(f"<h5 class='sub-title'>{title}</h5>")
        yield


# ---------------------------------------------------------------- 글 상자
def why(q, desc):
    html(f"<div class='d2-why'><h3>{q}</h3><p>{desc}</p></div>")


def d2_insight(text):
    html(f"<p class='d2-insight'>{text}</p>")


def help_block(text):
    html(f"<p class='help-block'>{text}</p>")


def lead_line(text):
    html(f"<p class='lead-line'>{text}</p>")


def note_small(text):
    html(f"<div class='note-small'>{text}</div>")


def link_sentence(text):
    html(f"<div class='link-sentence'><div>{text}</div></div>")


def expl(*items):
    html("<ul class='expl'>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")


def insight_callout(title, rows, nxt=None):
    """Shiny render_insight: 제목 + 점 목록 + (다음 단계)."""
    body = "".join(f"<div class='insight-row' style='--i:{i}'><span class='insight-dot'></span><div>{r}</div></div>"
                   for i, r in enumerate(rows, 1))
    nx = f"<div class='insight-next'>{nxt}</div>" if nxt else ""
    html(f"<div class='insight-callout'><span class='insight-title'>{title}</span>{body}{nx}</div>")


def ticks(values):
    """Shiny 슬라이더 아래 눈금 숫자 (Streamlit 슬라이더에는 눈금이 없어 따로 그린다)."""
    html("<div class='slider-ticks'>" + "".join(f"<span>{v}</span>" for v in values) + "</div>")


def table(df, escape=False, right=None, center=False):
    """right=None: 가운데 정렬·전체 폭 (Data 1 Shiny 표).
    right=[열 이름…]: Shiny renderTable 기본처럼 내용 폭만큼, 숫자 열(right)은 오른쪽·나머지는 왼쪽 정렬 (Data 2 표)."""
    if right is None and not center:
        html("<div class='tbl-wrap'>" + df.to_html(index=False, classes="ewha", border=0, escape=escape) + "</div>")
        return
    al = ["center"] * len(df.columns) if center else ["right" if c in right else "left" for c in df.columns]
    head = "".join(f"<th style='text-align:{a}'>{c}</th>" for c, a in zip(df.columns, al))
    rows = "".join("<tr>" + "".join(f"<td style='text-align:{a}'>{v}</td>" for v, a in zip(r, al)) + "</tr>"
                   for r in df.astype(str).itertuples(index=False))
    html(f"<div class='tbl-wrap'><table class='ewha compact'><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>")


# 예전 이름 (체험 탭 등)
def insight(text):
    html(f"<div class='insight-callout' style='padding:14px 20px'><div class='insight-row'><span class='insight-dot'></span>"
         f"<div>{text}</div></div></div>")


def placeholder(text):
    html(f"<div style='text-align:center;padding:40px 24px;background:#fff;border:1.5px dashed var(--g200);"
         f"border-radius:20px;color:var(--muted)'>{text}</div>")


# ---------------------------------------------------------------- 그래프
def base_layout(fig, height=360, legend=True, left=None):
    """Shiny d2_layout과 같은 그래프 모양."""
    fig.update_layout(
        height=height, showlegend=legend, dragmode=False,
        font=dict(family=FONT, color=INK2, size=12),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor=G900, bordercolor=G900, font=dict(family=FONT, color="#FFFFFF")),
        margin=dict(l=left if left is not None else 10, r=22, t=30, b=10),
        legend=dict(orientation="h", x=0, y=-0.22),
    )
    fig.update_xaxes(fixedrange=True, automargin=True, gridcolor=GRID, zerolinecolor="#C9D6CE", linecolor="#C9D6CE",
                     tickfont=dict(color=INK2), title_font=dict(color=MUTED))
    fig.update_yaxes(fixedrange=True, automargin=True, gridcolor=GRID, zerolinecolor="#C9D6CE", linecolor="#C9D6CE",
                     tickfont=dict(color=INK2), title_font=dict(color=MUTED))
    return fig


def chart(fig):
    st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)
