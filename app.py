"""P3 Streamlit 앱 (팀 Shiny 앱과 같은 구성·디자인). 실행: streamlit run app.py"""
import streamlit as st

TEAM_NAME = "빅데시"  # 과제 조건: 앱 제목은 팀 이름
SUBTITLE = "생수 소비와 기상 데이터 분석"

st.set_page_config(page_title=TEAM_NAME, page_icon="💧", layout="wide", initial_sidebar_state="collapsed")

from tabs import ai, data1, data2, experience, pca  # noqa: E402
from tabs.style import apply_css, footer, gnb  # noqa: E402

TABS = {"PCA": ("pca", pca.render), "Data 1": ("data1", data1.render), "Data 2": ("data2", data2.render),
        "AI": ("ai", ai.render), "내 조건으로 보기": ("exp", experience.render)}
BY_ID = {v[0]: k for k, v in TABS.items()}

# hero의 단계 카드를 누르면 ?tab=...&step=... 로 다시 열린다 → 그 탭·단계로 이동
qp = st.query_params
if "tab" in qp and qp["tab"] in BY_ID:
    st.session_state["nav"] = BY_ID[qp["tab"]]
    if "step" in qp and qp["step"].isdigit():
        st.session_state["goto"] = (f"step_{qp['tab']}", int(qp["step"]))
    st.query_params.clear()
st.session_state.setdefault("nav", "Data 1")  # Shiny와 같이 Data 1 탭으로 시작

apply_css()
choice = gnb(TEAM_NAME, SUBTITLE, list(TABS), key="nav")
TABS[choice][1]()
footer(TEAM_NAME)
