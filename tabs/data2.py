"""Data 2 | 국민건강영양조사(KNHANES) 2022–2024, 65세 이상.

팀 Shiny 앱 Data 2 탭(박제연 수정본: 필터 없음, 그림별 인사이트, 탭별 결론)의 구성·문구·그래프를 그대로 옮겼다.
숫자는 data2_cache.rds에서 뽑은 집계표(data/data2/*)를 쓴다 (tools/export_data2.py).
"""
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from tabs.style import (D2_BLUE, D2_GREEN, D2_ORANGE, base_layout, chart, d2_insight, help_block, hero, html, kpi_strip,
                        panel, shell, steps, table, why)

D = Path(__file__).resolve().parents[1] / "data" / "data2"
AGE = ["65–69", "70–74", "75–79", "80+"]
SEX_COL = {"남성": D2_BLUE, "여성": D2_GREEN}


@st.cache_data
def load():
    d = {p.stem: pd.read_csv(p) for p in D.glob("*.csv")}
    d["extra"] = json.loads((D / "y2024_extra.json").read_text(encoding="utf-8"))
    return d


def pct(x, k=1):
    return f"{100 * x:.{k}f}%"


def num(x, k=0):
    return f"{x:,.{k}f}"


def details(title):
    return st.expander(title)


# ---------------------------------------------------------------- 1. 데이터·EDA
def section_eda(d):
    why("총수분 AI 미달은 어느 집단에서 흔한가?", "수분 섭취 분포와 성별·연령대별 AI 미달 비율을 비교합니다.")
    stats = d["eda_stats"].set_index("period").loc["All"]
    age = d["eda_age5"].copy()
    with panel("분석 대상과 기준", note="AI 미달은 하루 관측 섭취량의 기준 비교이며, 실제 수분 부족이나 탈수를 진단하지 않습니다."):
        html("<p style='margin:0;color:var(--ink2)'>65세 이상 노인의 24시간 회상법(24RC) 자료를 분석합니다.</p>"
             "<ul class='expl' style='margin-top:6px'>"
             "<li><b>저섭취(AI 미달): </b>하루 총수분이 남성 2,100 mL / 여성 1,800 mL 미만(충분섭취량 기준).</li>"
             "<li><b>총수분(mL): </b>물(컵 × 200) + 식품 수분.</li>"
             "<li><b>보조 회귀: </b>식이 정보로 물 섭취량(컵)을 설명하며, AI 미달 여부는 예측하지 않습니다.</li></ul>"
             f"<p style='margin:0;color:var(--ink2);font-size:14px'>3개년 EDA 표본: {num(stats['n'])}명 · 연도별 내역은 아래 정제 상세 참고.</p>")
        with details("데이터 정제와 연도별 표본·변수 수"):
            html("<p style='color:var(--ink2)'>개인 × 식품 행렬을 구성해 연도별로 고차원 분석을 반복합니다.</p>"
                 "<ol style='color:var(--ink2);font-size:14px'><li>65세 이상 중 물 섭취량과 24RC 응답이 있는 개인을 선정합니다.</li>"
                 "<li>음식코드는 뒤 4자리로 통합하고, 2명 이상 섭취한 재료·음식을 남깁니다.</li>"
                 "<li>개인 × 재료·음식 행렬에 log1p(g)를 적용합니다. 미섭취는 0, 분산이 0인 변수는 제외합니다.</li></ol>")
            dm = d["dims"]
            table(pd.DataFrame({"연도": dm["year"], "개인": dm["n"], "재료": dm["ingredients"], "음식": dm["dishes"], "p": dm["p"],
                                "p/n": (dm["p"] / dm["n"]).round(2), "0 비율": [pct(v) for v in dm["sparsity"]],
                                "p > n": ["Yes" if v else "No" for v in dm["p_gt_n"]]}))
            help_block("p는 재료(f_)와 음식(d_) 변수 수입니다. 식품군(g_)은 별도 보조 분석에 사용합니다.")
            help_block("AI 기준: 보건복지부·한국영양학회, 2020 한국인 영양소 섭취기준. 65–74세·75세 이상 모두 남성 2,100 / 여성 1,800 mL/일. "
                       "<a href='https://kns.or.kr/FileRoom/FileRoom_view.asp?BoardID=Kdr&idx=108' target='_blank' rel='noopener noreferrer'>2020 KDRIs 공개자료</a> · "
                       "<a href='https://uemc.ac.kr/cancer/info/info_pg03_01.jsp?board_code=BOARD_1&board_sequence=19095&dept=&find=&search=&str_page=1' "
                       "target='_blank' rel='noopener noreferrer'>성별·연령별 수분 기준표 확인</a>")
            help_block("물(N_WAT_C)에는 보리차·결명자차·옥수수차 등이 포함됩니다. 중복 가능한 차류·물 기록은 식품 수분과 모델 입력에서 제외했으며, 조리수도 미포함입니다.")
            help_block("회귀는 식품 수분과의 직접적인 중복을 줄이기 위해 총수분 대신 물 섭취량을 사용합니다.")

    with panel("1. 하루 물 섭취량 분포"):
        wh = d["eda_water_hist"]
        fig = go.Figure(go.Bar(x=wh["bin"], y=wh["n"], marker_color=D2_BLUE, hovertemplate="%{x} 컵<br>n=%{y}<extra></extra>"))
        fig.add_vline(x=stats["median_cup"], line_dash="dash", line_color=D2_ORANGE)
        fig.update_xaxes(title="물 (컵/day)")
        fig.update_yaxes(title="표본 수")
        chart(base_layout(fig, 350, legend=False))
        d2_insight("1. 노인의 <b>절반은 하루에 물을 5컵(1 L), 또는 그보다 덜</b> 마심.")
        d2_insight("2. 5컵, 10컵과 같은 어림수에 응답이 몰려있음. → 자기보고 설문의 한계를 인식하고, AI 기준(음식 포함 총수분)에 맞춰 "
                   "음식으로 섭취하는 수분까지 고려함. 이를 통해 어림수 응답의 영향도 일부 완화됨.")

    with panel("2. 성별 총수분 섭취량 분포",
               note="막대: 성별 내 비율(비가중) · 점선: 성별 AI 기준. 두 패널은 같은 축 범위이며, 5명 미만 구간은 제외합니다."):
        th = d["eda_total_hist"].copy()
        totals = d["eda_trend"].groupby("sex_lab")["n"].sum()
        th["prop"] = th["n"] / th["sex_lab"].map(totals)
        xr, yr = [0, max(th["bin"].max() + 100, 2100)], [0, th["prop"].max() * 1.15]
        fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.06,
                            subplot_titles=[f"남성 (n={num(totals['남성'])})", f"여성 (n={num(totals['여성'])})"])
        for i, (sex, ai) in enumerate([("남성", 2100), ("여성", 1800)], 1):
            q = th[th["sex_lab"] == sex]
            fig.add_bar(x=q["bin"], y=q["prop"], width=200, marker_color=SEX_COL[sex], row=1, col=i, showlegend=False,
                        customdata=[f"{b - 100:,.0f}–{b + 100:,.0f} mL 미만<br>{n}명 / {totals[sex]:,}명" for b, n in zip(q["bin"], q["n"])],
                        hovertemplate="%{customdata}<br>성별 내 비율: %{y:.1%}<extra></extra>")
            fig.add_trace(go.Scatter(x=[ai, ai], y=yr, mode="lines", line=dict(color=SEX_COL[sex], dash="dash", width=2),
                                     hoverinfo="skip", showlegend=False), 1, i)
            fig.add_annotation(x=ai, y=yr[1], text=f"AI {ai:,} mL", showarrow=False, yanchor="bottom", row=1, col=i,
                               font=dict(size=12))
            fig.update_xaxes(title="총수분 (mL/day)", range=xr, row=1, col=i)
        fig.update_yaxes(title="성별 내 표본 비율", tickformat=".0%", range=yr, row=1, col=1)
        fig.update_layout(bargap=0)
        for ann in fig.layout.annotations[:2]:
            ann.y = 1.13
            ann.font = dict(size=13, color="#14241C")
        chart(base_layout(fig, 400, legend=False).update_layout(margin=dict(t=70)))
        d2_insight("노인 수분 섭취 부족 실태 확인: 음식 수분까지 더해도 65세 이상 노인의 61.1%가 총수분 기준(AI)에 못 미침.")

    with panel("3. 성별·연령대별 AI 미달 비율", note="AI 미달 비율·평균 총수분은 영양조사 가중치를 적용했습니다."):
        html(f"<p style='margin:0;color:var(--ink2);font-size:14px'>2022–2024 통합 · 4개 연령대: {' / '.join(AGE)}</p>")
        fig = go.Figure()
        for sex in ["남성", "여성"]:
            q = age[age["sex_lab"] == sex].set_index("age_band").loc[AGE]
            fig.add_bar(name=sex, x=AGE, y=q["low_rate"], marker_color=SEX_COL[sex], customdata=q["n"],
                        hovertemplate="%{x}<br>%{y:.1%} · n=%{customdata:,}<extra>" + sex + "</extra>")
        fig.update_layout(barmode="group")
        fig.update_xaxes(title="연령대")
        fig.update_yaxes(title="AI 미달 비율", tickformat=".0%", range=[0, 1])
        chart(base_layout(fig, 350))
        t = age.set_index(["sex_lab", "age_band"]).loc[[(s, a) for s in ["남성", "여성"] for a in AGE]].reset_index()
        table(pd.DataFrame({"성별": t["sex_lab"], "연령대": t["age_band"], "표본": t["n"],
                            "평균 총수분(mL)": t["mean_total"].round(0).map(lambda v: f"{v:.2f}"),
                            "AI 미달": [f"<span class='hl'>{pct(v)}</span>" if a in (AGE[0], AGE[3]) else pct(v)
                                      for a, v in zip(t["age_band"], t["low_rate"])]}))
        d2_insight("노인 안에서도 나이에 따라 미달 비율이 크게 다름. 65–69세는 충분섭취량(AI) 미달 비율이 약 절반(남 54%·여 47%)이지만, "
                   "<b>80세 이상은 10명 중 8명(남 81%·여 80%)</b>이 미달임.")

    with panel("EDA 결론"):
        d2_insight("<b>노인의 절반 이상(61.1%)이 총수분 기준에 못 미친다.</b> 이러한 경향은 노인 분포 안에서도 나이가 많을 수록 뚜렷해져서 "
                   "<b>80세 이상 10명 중 8명은 충분섭취량 미달</b>로 나타나는데, <b>나이 변수가 음수량과 뚜렷한 연관</b>을 가지고 있음을 파악했다.")


# ---------------------------------------------------------------- 2. PCA
def section_pca(d):
    why("AI 미달 집단의 식이패턴은 어떻게 다른가?", "PCA로 식품 변수를 요약합니다. Loading으로 축의 의미를 읽고, 집단별 평균 score를 비교합니다.")
    with panel("1. Scree plot: 주성분별 설명률",
               note="설명률은 표준화된 전체 식품 변수의 분산 기준입니다. 물 섭취량의 예측 정확도를 뜻하지 않습니다."):
        sc = d["y2024_scree"].sort_values("pc")
        fig = go.Figure(go.Scatter(x=sc["pc"], y=sc["variance"], mode="lines+markers", line=dict(color=D2_GREEN),
                                   hovertemplate="PC%{x}<br>개별 설명률: %{y:.2%}<extra></extra>"))
        fig.update_xaxes(title="주성분 (PC)", tickmode="array", tickvals=sc["pc"])
        fig.update_yaxes(title="개별 설명률", tickformat=".1%", range=[0, sc["variance"].max() * 1.15])
        chart(base_layout(fig, 320, legend=False))
        c2 = sc.loc[sc["pc"] == 2, "cumulative"].iloc[0]
        html(f"<p style='margin:0;color:var(--ink2);font-size:14px'>2024년: PC1은 {pct(sc['variance'].iloc[0])}, PC1–PC2는 합계 {pct(c2)}, "
             f"표시한 PC {int(sc['pc'].max())}개는 합계 {pct(sc['cumulative'].iloc[-1])}의 식품 섭취 변동을 설명합니다.</p>")
        d2_insight("1. 앞쪽 PC 몇 개가 크게 설명하다 뚝 떨어지는 양상이 나타나지 않고, PC1은 0.8%, 20개를 합쳐도 8.7%로 저조함. → 노인의 식단이 "
                   "<b>뚜렷한 공통된 패턴으로 나타나지 않고</b>, PC1–3은 식단 전체가 아닌 노인 식단 사이 '가장 두드러지는 차이 몇 가지'로 해석함.")

    with panel("2. PC별 주요 식품 loading",
               note="절댓값 상위 10개 식품. 부호는 PC 내 방향이며 물 섭취와의 관련 방향이 아닙니다. PC 구성·부호는 연도별로 달라집니다. "
                    "식품명·코드는 마우스를 올려 확인하세요."):
        with st.container(key="pill_pc"):
            pc = st.radio("주성분", ["PC1", "PC2", "PC3"], horizontal=True, key="d2_pc")
        q = d["y2024_loading"].query("pc == @pc")
        q = q.loc[q["loading"].abs().sort_values(ascending=False).index].head(10).sort_values("loading")
        labels = [n if len(n) <= 23 else n[:22] + "…" for n in q["name"]]
        fig = go.Figure(go.Bar(x=q["loading"], y=q["var"], orientation="h",
                               marker_color=[D2_ORANGE if v < 0 else D2_GREEN for v in q["loading"]],
                               customdata=[f"{n}<br>코드: {v}" for n, v in zip(q["name"], q["var"])],
                               hovertemplate="%{customdata}<br>Loading: %{x:.3f}<extra></extra>"))
        fig.update_yaxes(tickmode="array", tickvals=q["var"], ticktext=labels)
        fig.update_xaxes(title="PC 구성 가중치 (loading)", zeroline=True)
        fig.update_layout(title=dict(text=pc))
        chart(base_layout(fig, 430, legend=False).update_layout(margin=dict(t=40)))
        d2_insight("PC1은 <b>양식 재료</b>(치즈·크림·파스타), PC2는 <b>한식 양념</b>(간장·마늘·고춧가루) vs 양식, PC3은 <b>해산물</b>(해삼·멍게·소라) 방향.")
        d2_insight("PC2는 먹은 식품 가짓수와 r = 0.63으로, <b>양념한 반찬을 여러 가지 먹을수록</b> 높음.")

    with details("보조 해석 · 식품군 PCA loading heatmap"):
        gl, gv = d["y2024_group_load"], d["y2024_group_var"]
        z = gl.pivot_table(index="name", columns="pc", values="loading", sort=False)[["PC1", "PC2", "PC3"]]
        lim = abs(z.to_numpy()).max()
        labs = [f"{p} ({pct(v)})" for p, v in zip(gv["pc"], gv["variance"])]
        fig = go.Figure(go.Heatmap(x=labs, y=list(z.index), z=z.to_numpy(), zmid=0, zmin=-lim, zmax=lim,
                                   colorscale=[[0, D2_ORANGE], [0.5, "#F7F4EC"], [1, D2_GREEN]],
                                   hovertemplate="%{y}<br>%{x}<br>loading=%{z:.3f}<extra></extra>"))
        chart(base_layout(fig, 560, legend=False))
        help_block("재료·음식을 식품군 수준으로 단순화한 별도의 PCA입니다. 위 고차원 PCA의 PC1–PC3와 같은 축이 아닙니다.")

    with panel("3. AI 미달·이상 집단의 식이패턴 비교",
               note="Score는 해당 연도 전체 표본의 표준편차(SD) 단위이며, 0은 전체 평균입니다. 집단 평균은 비가중·성별·나이 미보정이며 "
                    "유의성 검정은 하지 않았습니다. 연도 간 직접 비교는 불가합니다."):
        html("<p style='margin:0;color:var(--ink2)'>집단 간 score 차이를 위 PC별 식품 loading과 함께 해석하세요.</p>")
        g = d["y2024_pc_groups"]
        lim = max(0.5, g["mean_score"].abs().max() * 1.25)
        fig = go.Figure()
        for grp, col in [("AI 미달", D2_ORANGE), ("AI 이상", D2_BLUE)]:
            q = g[g["group"] == grp].set_index("pc").loc[["PC1", "PC2", "PC3"]]
            fig.add_bar(name=grp, x=list(q.index), y=q["mean_score"], marker_color=col,
                        customdata=[f"{grp} · {p}<br>n={n:,}" for p, n in zip(q.index, q["n"])],
                        hovertemplate="%{customdata}<br>평균 score: %{y:.3f} SD<extra></extra>")
        fig.update_layout(barmode="group")
        fig.update_xaxes(title="주성분")
        fig.update_yaxes(title="집단 평균 score (SD)", range=[-lim, lim], zeroline=True, zerolinecolor="#888888", tickformat=".2f")
        chart(base_layout(fig, 360))
        lo = g[(g["pc"] == pc) & (g["group"] == "AI 미달")].iloc[0]
        hi = g[(g["pc"] == pc) & (g["group"] == "AI 이상")].iloc[0]
        html(f"<p style='margin:0;color:var(--ink2);font-size:14px'>2024년 {pc}: AI 미달 {lo['mean_score']:.2f} SD (n={lo['n']:,}), "
             f"AI 이상 {hi['mean_score']:.2f} SD (n={hi['n']:,}). 평균 차이(미달 − 이상)는 {lo['mean_score'] - hi['mean_score']:+.2f} SD입니다.</p>")
        d2_insight("가장 크게 갈리는 축은 <b>PC2</b>(미달 −0.21 vs 이상 +0.32 SD). 수분이 부족한 노인은 한식 반찬도, 양식도 덜 먹는 <b>'간단한 식사'</b> 쪽에 있음.")

    help_block("<b>해석 주의: </b>총수분과 식이 변수는 식품 수분 정보를 공유합니다. Score 차이는 집단의 기술적 특성이며, 원인이나 분류 성능을 뜻하지 않습니다.")
    html("<div style='height:12px'></div>")
    with details("보조 확인 · 식이패턴과 물 섭취량의 상관"):
        c = d["y2024_cor"].set_index("pc").loc[["PC1", "PC2", "PC3"]]
        s = c["water"].abs().idxmax()
        take = "표시한 PC와 물 섭취량의 선형 관련성은 작습니다." if c["water"].abs().max() < 0.2 else "표시한 PC 중 물 섭취량과 가장 큰 상관을 보이는 축을 확인하세요."
        html(f"<p style='color:var(--ink2)'><b>{take}</b> 2024년 절댓값이 가장 큰 상관: {s}의 r = {c.loc[s, 'water']:.3f}.</p>")
        table(pd.DataFrame({"주성분": c.index, "물 섭취량과의 r": c["water"].map(lambda v: f"{v:.3f}"),
                            "섭취 식품 변수 수와의 r": c["items"].map(lambda v: f"{v:.3f}")}))
        html(f"<p style='color:var(--ink2);font-size:14px'>섭취 식품 변수 수와 물 섭취량의 상관: r = {d['extra']['item_water_cor']:.3f}.</p>")
        help_block("Pearson r은 −1~1이며, 0에 가까울수록 선형 관련성이 작습니다. 섭취 식품 변수 수는 섭취량이 0보다 큰 재료·음식 변수 수로, "
                   "실제 반찬 가짓수와 다릅니다. 상관은 인과관계를 뜻하지 않습니다.")
    html("<div style='height:18px'></div>")
    with panel("PCA 결론"):
        d2_insight("노인의 식단은 몇 개 유형으로 요약되지 않을 만큼 다양하지만, 수분이 부족한 노인은 <b>반찬 가짓수가 적은 '간단한 식사'</b> 쪽에 있음 "
                   "(PC2: 미달 −0.21 vs 이상 +0.32 SD).")
        d2_insight("→ 그렇다면 노인의 식단을 통해 <b>물을 얼마나 마시는지</b>도 알 수 있을까? 음식 수분을 뺀 <b>마시는 물</b>로 다음 탭에서 확인함.")


# ---------------------------------------------------------------- 3. 보조 회귀
def section_reg(d):
    why("식단으로 마시는 물의 양을 설명할 수 있을까?",
        "음식 수분을 뺀 마시는 물(컵)을 식품 변수 약 2,200개로 예측합니다. 변수가 사람보다 많아(p > n) 일반 회귀 대신 "
        "PCR·Ridge·LASSO·Elastic net을 10-fold CV로 비교합니다.")
    help_block("<b>분석 범위: </b>물 섭취량 예측을 위한 보조 분석입니다. AI 미달 집단의 특성이나 분류 정확도를 평가하지 않습니다.")
    html("<div style='height:12px'></div>")
    cv = d["y2024_cv"]
    with panel("1. PCR: PC 개수별 CV MSE", note="점선은 CV MSE가 가장 작은 PC 개수입니다. MSE가 작을수록 예측 오차가 작습니다."):
        pp = d["y2024_pcr_path"]
        best = pp.loc[pp["mse"].idxmin(), "m"]
        fig = go.Figure(go.Scatter(x=pp["m"], y=pp["mse"], mode="lines+markers", line=dict(color=D2_GREEN),
                                   hovertemplate="PC %{x}개<br>CV MSE %{y:.3f}<extra></extra>"))
        fig.add_vline(x=best, line_dash="dash", line_color=D2_ORANGE)
        fig.update_xaxes(title="PC 개수")
        fig.update_yaxes(title="CV MSE (컵²)")
        chart(base_layout(fig, 350, legend=False))
        d2_insight("PC 39개일 때 오차가 가장 작지만(7.52), 모든 사람을 평균으로 찍는 것(7.78)보다 <b>겨우 0.26 낮음</b>. 이는 한 스푼의 물 양 정도로, "
                   "식이패턴으로만 음수량을 파악하기 어려움을 시사함.")
    with panel("2. 모델별 CV MSE 비교",
               note="Null: 평균 예측 · Demographics: 성별·나이 기준선. 식이 모델은 성별·나이를 포함하지 않아 식이 정보의 추가 기여는 평가할 수 없습니다. "
                    "MSE 단위는 컵²이며, 같은 CV로 튜닝·비교한 탐색 결과입니다."):
        table(pd.DataFrame({"모델": cv["model"], "CV MSE": cv["mse"].map(lambda v: f"{v:.2f}"), "사용 변수/PC 수": cv["n_vars"].map(lambda v: f"{v:.2f}"),
                            "Null 대비 개선": [pct(v) for v in cv["improve"]]}))
        diet = cv[~cv["model"].isin(["Null", "Demographics"])]
        b = diet.loc[diet["mse"].idxmin()]
        html(f"<p style='margin:0;color:var(--ink2);font-size:14px'>식이 모델 중 최소 CV MSE: {b['model']} · 평균 기준선 대비 개선율 {pct(b['improve'])}. "
             "예측력 비교이며 식품·식이패턴의 인과적 중요도를 뜻하지 않습니다.</p>")
        d2_insight("식품 변수를 다 써도 최고 모델(PCR)이 평균 예측 대비 <b>3.4% 개선</b>에 그침. 성별·나이 2개만 쓴 모델(2.7%)과 비슷한 수준 → "
                   "<b>식단으로는 마시는 물이 거의 설명되지 않음</b>.")
    with panel("3. 모델이 남긴 식품·음식"):
        with details("모델·표시 개수 변경 (기본: LASSO)"):
            a, b2 = st.columns(2)
            model = a.selectbox("모델", ["LASSO", "Elastic net"], key="d2_model")
            food_n = b2.slider("표시할 최대 식품 수", 5, 30, 20, 5, key="d2_food_n")
        sel = d["y2024_selected"].query("model == @model and rule == 'lambda.min'").copy()
        sel = sel.loc[sel["coef"].abs().sort_values(ascending=False).index]
        html(f"<p style='margin:0;color:var(--ink2);font-size:14px'>{model} · 최소 CV 오차 기준 · 모델에 남은 식품: {len(sel)}개 (계수가 0이 아닌 식품)</p>")
        one = d["selection_all"].query("rule == 'lambda.1se' and model in ['LASSO', 'Elastic net']")
        help_block(f"더 보수적인 1-SE 기준에서는 {one['year'].nunique()}개 연도 모두 두 모델에서 남은 식품이 없었습니다."
                   if len(one) and (one["n"] == 0).all() else "1-SE 기준 결과는 연도·모델마다 다릅니다.")
        d2_insight("최소 오차 기준으로는 17개 식품이 남지만, 조금 더 엄격한 <b>1-SE 기준에서는 0개</b> → 물 섭취와 뚜렷하게 연결된 식품은 없음.")
        top = sel.head(food_n).sort_values("coef")
        fig = go.Figure(go.Bar(x=top["coef"], y=top["name"], orientation="h",
                               marker_color=[D2_ORANGE if v < 0 else D2_GREEN for v in top["coef"]],
                               hovertemplate="%{y}<br>%{x:+.4f}컵<extra></extra>"))
        fig.update_xaxes(title="회귀계수 (컵)")
        chart(base_layout(fig, 600, legend=False))
        with details("모델에 남은 식품의 코드·계수 보기"):
            t = sel.head(food_n)
            table(pd.DataFrame({"코드": t["var"], "식품": t["name"], "계수": t["coef"].map(lambda v: f"{v:.2f}"),
                                "식품군": [("—" if pd.isna(v) else f"{int(v):02d}") for v in t["fgrp"]]}))
        help_block("계수 +/−는 물 섭취량과의 관련 방향이며, AI 미달 위험을 뜻하지 않습니다. 성별·나이 미보정, 단위는 log1p(섭취 g) 1단위당 컵입니다. "
                   "희귀·상관 식품의 선택은 불안정할 수 있습니다.")
    with panel("회귀 결론"):
        d2_insight("식단을 다 써도 마시는 물은 거의 설명되지 않음(최고 3.4% 개선, 예측 오차 약 10 mL 감소). <b>마시는 물은 식단과 따로 움직임.</b>")
        d2_insight("→ 그나마 2024년에 보인 약한 관계도 우연일 수 있음. <b>다른 해에도 반복되는지</b> 다음 탭에서 확인함.")


# ---------------------------------------------------------------- 4. 3개년 검증
def section_val(d):
    why("2024년 결과는 다른 해에도 반복될까?",
        "2022·2023년에도 같은 분석을 따로 반복해, 모델 성능 → 선택된 식품 → PC 방향이 해마다 일관된지 확인합니다.")
    yc = {2022: D2_ORANGE, 2023: D2_BLUE, 2024: D2_GREEN}
    with panel("1. 연도별 모델 개선율", note="평균 예측 대비 CV MSE 개선율입니다. 양수는 개선, 음수는 악화이며 모델의 우열이 해마다 반복되는지 살펴봅니다."):
        cv = d["cv_all"].query("model != 'Null'")
        order = list(dict.fromkeys(cv["model"]))
        fig = go.Figure()
        for yr, col in yc.items():
            q = cv[cv["year"] == yr].set_index("model").loc[order]
            fig.add_bar(name=str(yr), x=order, y=q["improve"], marker_color=col,
                        hovertemplate="%{x}<br>%{y:.1%}<extra>" + str(yr) + "</extra>")
        fig.update_layout(barmode="group")
        fig.update_yaxes(title="평균 대비 개선율", tickformat=".0%")
        chart(base_layout(fig, 380))
        d2_insight("식단 모델의 개선율은 해마다 오락가락하고, 2022·2023년에는 평균 예측보다 못한 경우(음수)도 있음. → "
                   "<b>'식단으로 마시는 물을 거의 못 맞힌다'는 결과는 3년 내내 같음</b>.")
    with panel("2. LASSO 선택 식품의 안정성", note="최소 CV 오차 기준으로 2개 연도 이상 선택된 식품입니다. 후보연도수는 해당 식품이 실제 분석 변수에 포함된 연도 수입니다."):
        stab = d["stability"]
        cnt = stab["n_years"].value_counts().reindex([1, 2, 3], fill_value=0)
        html(f"<p style='margin:0;color:var(--ink2);font-size:14px'>선택된 연도 수별 식품: 1개년 {cnt[1]}개 / 2개년 {cnt[2]}개 / 3개년 {cnt[3]}개. "
             "대부분의 식품이 한 해에만 선택되는지 확인합니다.</p>")
        r = stab[stab["n_years"] >= 2]
        table(pd.DataFrame({"식품": r["name"], "선택연도": r["years"], "후보연도수": r["eligible_years"],
                            "방향일치": ["Yes" if v else "No" for v in r["same_sign"]], "평균계수": r["mean_coef"].map(lambda v: f"{v:.2f}")}))
        d2_insight("LASSO가 고른 식품 33개 중 <b>28개가 한 해에만</b> 선택됐고, 3년 모두 선택된 건 마늘 하나. → 특정 식품이 물 섭취와 관련 있다고 말하기 어려움.")
    with panel("3. 식품군별 물 섭취량과의 관련성",
               note="성별·나이와 모든 식품군을 함께 포함한 비가중 OLS 계수 및 탐색적 95% 신뢰구간입니다. 복합표본·다중비교 보정은 적용하지 않았습니다."):
        gf = d["group_fit"]
        lev = gf.groupby("name")["estimate"].mean().sort_values().index.tolist()
        fig = go.Figure()
        for i, (yr, col) in enumerate(yc.items()):
            q = gf[gf["year"] == yr].set_index("name").loc[lev]
            fig.add_scatter(x=q["estimate"], y=[j + 1 + (i - 1) * 0.22 for j in range(len(lev))], mode="markers", name=str(yr),
                            marker=dict(color=col, size=7),
                            error_x=dict(type="data", symmetric=False, array=q["hi"] - q["estimate"],
                                         arrayminus=q["estimate"] - q["lo"], color=col),
                            customdata=list(q.index), hovertemplate="%{customdata}<br>%{x:.3f}<extra>" + str(yr) + "</extra>")
        fig.add_vline(x=0, line_dash="dash", line_color="#7f7f7f")
        fig.update_yaxes(tickmode="array", tickvals=list(range(1, len(lev) + 1)), ticktext=lev)
        fig.update_xaxes(title="회귀계수 (컵)")
        chart(base_layout(fig, 700))
        d2_insight("식품군 단위로는 채소류·난류·종실류(+), <b>음료류(−)</b>가 3년 내내 같은 방향. 음료가 물을 대신할 가능성은 <b>단서</b> 수준임(다중비교 보정 전).")
    with panel("검증 결론"):
        d2_insight("식단으로 마시는 물을 설명하기 어렵다는 결론은 <b>3개년 모두 반복</b>됨. 반면 개별 식품의 선택은 해마다 바뀌어 믿기 어려운 것을 확인함.")


# ---------------------------------------------------------------- 5. 결론
def section_conclusion(d):
    why("수분 섭취가 적은 노인은 어떤 특성으로 구분할 수 있는가?", "앞의 네 단계를 정리합니다.")
    stats = d["eda_stats"].set_index("period").loc["All"]
    age = d["eda_age5"]
    old = age[age["age_band"] == "80+"].set_index("sex_lab")
    young = age[age["age_band"] == "65–69"].set_index("sex_lab")
    old_rate = " / ".join(f"{s} {pct(old.loc[s, 'low_rate'])}" for s in ["남성", "여성"])
    gap = " / ".join(f"{s} {num(young.loc[s, 'mean_total'] - old.loc[s, 'mean_total'])} mL" for s in ["남성", "여성"])
    rates = " / ".join(f"{s} " + " → ".join(pct(v) for v in age[age["sex_lab"] == s].set_index("age_band").loc[AGE, "low_rate"])
                       for s in ["남성", "여성"])
    demo = d["extra"]["demo_coef"]
    cva = d["cv_all"].query("model != 'Null'")
    wins = [int(y) for y, q in cva.groupby("year")
            if q.loc[q["model"] == "Demographics", "mse"].iloc[0] < q.loc[q["model"] != "Demographics", "mse"].min()]
    baseline = (f"{'·'.join(map(str, wins))}년에는 성별·나이 기준선이 모든 식이 모델보다 오차가 작았습니다. 예측력 비교이며 인과적 영향력의 순위는 아닙니다."
                if wins else "모델별 예측 오차 비교는 요인의 인과적 영향력 순위를 뜻하지 않습니다.")
    cons = d["selection_all"].query("rule == 'lambda.1se'")
    conservative = ("보수적인 1-SE 기준에서는 모든 연도의 LASSO·Elastic net이 식품을 하나도 선택하지 않았습니다." if len(cons) and (cons["n"] == 0).all()
                    else "선택 식품 수는 규제 강도에 따라 달라집니다. 최소 오차·1-SE 기준을 함께 확인하세요.")
    gf = d["group_fit"]
    pos = [n for n, q in gf.groupby("name") if q["year"].nunique() == 3 and (q["estimate"] > 0).all() and (q["p_value"] < .05).sum() >= 2]
    if pos:
        sig = ", ".join(f"{n} {'·'.join(map(str, gf[(gf['name'] == n) & (gf['p_value'] < .05)]['year']))}년" for n in pos)
        positive = f"{'·'.join(pos)}: 3개년 모두 물 섭취량과 양의 관련(성별·나이·다른 식품군 보정). 명목 p<0.05: {sig}. 다중비교 미보정 탐색 결과입니다."
    else:
        positive = "3개년 모두 양의 방향이고 2개년 이상 명목 p<0.05인 식품군은 없었습니다."
    bev = gf[gf["name"] == "음료류"].sort_values("year")
    if len(bev) == 3 and (bev["estimate"] < 0).all():
        sy = bev[bev["p_value"] < .05]["year"]
        beverage = f"음료류는 3개년 모두 음의 방향이지만, 명목 p<0.05인 연도는 {('·'.join(map(str, sy)) + '년') if len(sy) else '없음'}입니다. 실제 대체 효과가 확인된 것은 아닙니다."
    else:
        beverage = "음료류의 관련 방향과 불확실성은 연도별 결과에서 함께 확인해야 합니다."
    stb = d["stability"].query("n_years >= 2 and same_sign")
    stable = ("개별 식품에서는 " + ", ".join(f"{n} ({k}개년, {'+' if c > 0 else '−'})" for n, k, c in zip(stb["name"], stb["n_years"], stb["mean_coef"]))
              + "가 반복 선택됐습니다. 식품군 회귀와 개별 식품 LASSO는 서로 다른 분석입니다.")

    with panel("1. 고령층일수록 AI 미달 비율이 높다"):
        html(f"<ul class='expl' style='margin-top:0'><li><b>AI 미달 비율(가중): </b>65세 이상 전체 <b>{pct(stats['low_rate'])}</b> · 80세 이상 {old_rate}.</li>"
             f"<li><b>총수분 격차: </b>80세 이상은 65–69세보다 하루 {gap} 적습니다(성별 내 가중 평균).</li></ul>")
        with details("세부 연령대·보정 결과"):
            html(f"<p style='color:var(--ink2)'>65–69 → 70–74 → 75–79 → 80+의 AI 미달 비율: {rates}</p>"
                 f"<p style='color:var(--ink2)'>2024년 보정 LASSO: 나이 1세당 {demo['age']:+.2f}컵/일 · 여성은 남성 대비 {demo['sex']:+.2f}컵/일. "
                 "인과효과나 개인의 노화에 따른 변화는 아닙니다.</p>")
    with panel("2. AI 미달 집단의 식이 특성은 PCA로 비교한다"):
        g = d["y2024_pc_groups"]
        lo = g[(g["pc"] == "PC2") & (g["group"] == "AI 미달")].iloc[0]
        hi = g[(g["pc"] == "PC2") & (g["group"] == "AI 이상")].iloc[0]
        c2 = d["y2024_cor"].set_index("pc").loc["PC2"]
        html(f"<p style='margin:0 0 8px;color:var(--ink2)'><b>집단 차이: </b>2024년 PC2: AI 미달 {lo['mean_score']:.2f} SD (n={lo['n']:,}), "
             f"AI 이상 {hi['mean_score']:.2f} SD (n={hi['n']:,}). 평균 차이(미달 − 이상)는 {lo['mean_score'] - hi['mean_score']:+.2f} SD입니다.</p>"
             "<p style='margin:0;color:var(--ink2)'>해당 연도의 PC2 loading과 함께 읽으세요. 비가중·미보정 비교이며, 총수분과 식이 변수는 식품 수분 정보를 "
             "공유하므로 원인·분류 성능으로 해석하지 않습니다.</p>")
        with details("식품 변수 수와 물 섭취량의 관계"):
            html(f"<p style='color:var(--ink2)'>2024년 비영 식품 변수 수와의 상관: PC2 r={c2['items']:.2f}, 물 섭취량 r={d['extra']['item_water_cor']:.2f}. "
                 "재료·음식을 함께 센 값이므로 실제 반찬 가짓수나 '한식 식사'를 뜻하지 않습니다.</p>")
    with panel("3. 보조 분석: 식이 정보의 예측력과 반복성을 함께 본다"):
        pcr = d["cv_all"].query("model == 'PCR'").sort_values("year")
        pcr_txt = ", ".join(f"{int(y)}년 {100 * v:+.1f}%" for y, v in zip(pcr["year"], pcr["improve"]))
        stab = d["stability"]
        html("<ul class='expl' style='margin-top:0'>"
             f"<li><b>PCR 개선율(평균 예측 대비): </b>{pcr_txt}. 연도별로 일관되지 않습니다.</li>"
             f"<li><b>선택의 안정성: </b>LASSO 선택 식품 {len(stab)}개 중 {int((stab['n_years'] == 1).sum())}개는 한 해에만 선택됐습니다.</li></ul>")
        help_block("전체 노인의 물 섭취량 예측 결과이며, AI 미달 여부에 대한 예측은 아닙니다.")
        with details("모델 비교 해석"):
            html(f"<p style='color:var(--ink2)'>{baseline}</p><p style='color:var(--ink2)'>{conservative}</p>"
                 "<p style='color:var(--ink2)'>식이 모델과 성별·나이 기준선은 별도 모델이므로 식이 정보의 추가 기여는 검증하지 않았습니다.</p>")
        with details("연도별로 반복되는 식품·식품군의 관련성"):
            html(f"<p style='color:var(--ink2)'>{positive}</p><p style='color:var(--ink2)'>{beverage}</p><p style='color:var(--ink2)'>{stable}</p>")
    with panel("최종 결론"):
        d2_insight("수분 섭취가 적은 노인은 <b>나이</b>로 가장 뚜렷하게 구분됨(80세 이상 10명 중 8명 미달). 식생활로 보면 반찬 가짓수가 적은 간단한 식사 쪽에 있지만, "
                   "<b>마시는 물의 양은 식단으로 거의 설명되지 않음</b>. → 고령 노인의 물 섭취는 식사와 별개로 확인해야 함.")
    with panel("제언"):
        html("<ul class='expl' style='margin-top:0'><li><b>고령층 우선: </b>75세 이상, 특히 80세 이상의 수분 섭취 확인·안내를 우선합니다.</li>"
             "<li><b>섭취 습관 확인: </b>간단히 식사하는 노인의 물 섭취도 살펴봅니다. 반찬 수 증가의 효과는 확인되지 않았습니다.</li>"
             "<li><b>물·음료 구분: </b>음료도 수분에 기여하므로 각각 확인합니다. 물과 음료의 대체 효과는 단정할 수 없습니다.</li></ul>")
    with details("분석의 한계와 해석 범위"):
        html("<ul class='expl' style='margin-top:0'><li>24RC 하루 기록과 자기보고 물은 장기적인 평소 섭취를 완전히 반영하지 않습니다.</li>"
             "<li>횡단면 자료이므로 인과관계를 판단할 수 없습니다. AI 미달은 실제 부족·탈수 유병률이 아닙니다.</li>"
             "<li>물과 겹칠 수 있는 차류를 제외하고 조리수도 포함하지 않아 총수분은 과소 추정될 수 있습니다.</li>"
             "<li>고차원 모델은 비가중 탐색 분석이며 CV 튜닝과 평가가 분리되지 않았습니다.</li>"
             "<li>희귀 식품, 재료·음식의 중복 표현, 복합표본 및 미측정 교란변수에 유의해야 합니다.</li></ul>")
        help_block("자료: 국민건강영양조사 KNHANES 2022–2024, 65세 이상. 총수분 AI 기준: 2020 한국인 영양소 섭취기준. 상세 출처는 데이터·EDA의 정제 상세에 있습니다.")


# ---------------------------------------------------------------- 화면
def render():
    d = load()
    stats = d["eda_stats"].set_index("period").loc["All"]
    old = d["eda_age5"].query("age_band == '80+'").set_index("sex_lab")["low_rate"]
    latest = d["dims"].sort_values("year").iloc[-1]
    hero("국민건강영양조사 2022–2024 · 65세 이상", "수분 섭취량이 적은 노인은 누구인가?",
         "하루 총수분이 충분섭취량(AI)에 못 미치는 노인 집단의 인구학적·식이 특성을 탐색합니다. 24시간 회상 자료를 바탕으로 현황, "
         "식이패턴(PCA), 보조 회귀, 3개년 검증 순서로 살펴봅니다.",
         [("1", "데이터·EDA", "AI 미달은 어느 집단에 많을까?"), ("2", "PCA", "식이패턴은 어떻게 다를까?"),
          ("3", "보조 회귀", "식이만으로 물 섭취를 설명할 수 있을까?"), ("4", "3개년 검증", "다른 연도에도 반복될까?"),
          ("5", "결론", "누가 저섭취이고 어디까지 설명할까?")], tab="data2", five=True)
    kpi_strip([dict(label="분석 대상 노인", value=f"{int(stats['n']):,}", unit="명", sub="2022–2024 통합 · 65세 이상"),
               dict(label="총수분 AI 미달 비율", value=f"{100 * stats['low_rate']:.1f}", unit="%", sub="성별 AI 기준 미만 (가중 비율)"),
               dict(label="80세 이상 AI 미달", text=f"남 {100 * old['남성']:.0f}% · 여 {100 * old['여성']:.0f}%", sub="성별 가중 비율"),
               dict(label=f"식품 변수 수 p ({int(latest['year'])}년)", value=f"{int(latest['p']):,}", unit="개",
                    sub=f"n={int(latest['n']):,}" + (" · p > n 고차원 자료" if latest["p_gt_n"] else ""))])
    main, _ = shell(side=False)
    with main:
        i = steps(["데이터·EDA", "PCA", "보조 회귀", "3개년 검증", "결론"], key="step_data2")
        [section_eda, section_pca, section_reg, section_val, section_conclusion][i](d)
