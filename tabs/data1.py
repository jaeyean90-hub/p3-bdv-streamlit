"""Data 1 | 생수 소비 × 기상 데이터. 팀 Shiny 앱 Data 1 탭의 화면·문구·계산을 그대로 옮겼다.

슬라이더(저소비 기준 · 한랭기 기준 · 기온 변화폭)를 바꾸면 Shiny처럼 모든 결과를 다시 계산한다.
로지스틱 회귀(R의 glm binomial)는 같은 방식(IRLS)으로 numpy에서 직접 푼다.
지도: southkorea-maps (KOSTAT 2013 시도 경계, 단순화본).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from tabs.style import (ticks, AMBER_D, G300, G700, G900, INK, MUTED, RED, base_layout, chart, chart_card, control_panel,
                        cp_group, hero, html, insight_callout, kpi_strip, lead_line, link_sentence, note_small, shell,
                        step_box, steps, table)

ROOT = Path(__file__).resolve().parents[1] / "data"
W = ["평균기온", "폭염일수", "평균습도"]
SHORT = {"서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천", "광주광역시": "광주",
         "대전광역시": "대전", "울산광역시": "울산", "세종특별시": "세종", "경기도": "경기", "강원도": "강원",
         "충청북도": "충북", "충청남도": "충남", "전라북도": "전북", "전라남도": "전남", "경상북도": "경북",
         "경상남도": "경남", "제주특별자치도": "제주"}
DEFAULTS = {"d1_cut": 30, "d1_cold": 13, "d1_delta": 2.0}


def r1(x):
    """R의 round(x, 1)을 paste할 때와 같은 표기 (80.0 → 80, 53.3 → 53.3)."""
    return f"{round(float(x), 1):g}"


# ---------------------------------------------------------------- 계산 (Shiny server와 같은 순서)
@st.cache_data
def load_raw():
    raw = pd.read_csv(ROOT / "data1" / "sales_weather.csv", encoding="utf-8-sig")
    df = raw.dropna(subset=["생수매출", "생수비중"]).query("생수매출 > 0").copy()
    df["연도"], df["월"] = df["ym"] // 100, df["ym"] % 100
    return df, raw.shape


@st.cache_data
def load_geo():
    return json.loads((ROOT / "data1" / "korea_provinces.json").read_text(encoding="utf-8"))


def logit_fit(X, y, iters=50):
    """R glm(family=binomial)과 같은 IRLS. 절편 포함 X를 받는다."""
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(X @ b)))
        w = np.clip(p * (1 - p), 1e-10, None)
        z = X @ b + (y - p) / w
        nb = np.linalg.solve(X.T @ (X * w[:, None]), X.T @ (w * z))
        if np.max(np.abs(nb - b)) < 1e-10:
            return nb
        b = nb
    return b


@st.cache_data
def analysis(cut, cold, delta):
    df, _ = load_raw()
    df = df.copy()
    g = df.groupby("시도")
    df["상대소비지수"] = df["생수매출"] / g["생수매출"].transform("mean") * 100
    df["상대매장지수"] = df["매장수"] / g["매장수"].transform("mean")
    df["저소비"] = (df["상대소비지수"] <= g["상대소비지수"].transform(lambda s: s.quantile(cut / 100))).astype(int)

    # Step 1: 기상 변수 표준화 로지스틱 회귀 (log 상대매장지수 통제)
    m = df.dropna(subset=W + ["상대매장지수"]).query("상대매장지수 > 0").copy()
    Z = m[W].apply(lambda s: (s - s.mean()) / s.std())
    Xz = np.column_stack([np.ones(len(m)), Z.to_numpy(), np.log(m["상대매장지수"])])
    bz = logit_fit(Xz, m["저소비"].to_numpy(float))
    coef = pd.DataFrame({"변수": W, "효과크기": bz[1:4]})

    # Step 2: 월별 발생률, 지역별 지속률
    monthly = df.groupby("월")["저소비"].mean().mul(100).rename("저소비발생률").reset_index()
    stt = (df.assign(t=df["연도"] * 12 + df["월"]).groupby(["시도", "t"])["저소비"].mean().ge(0.5)
           .rename("low").reset_index())
    nxt = stt.rename(columns={"t": "t_prev", "low": "next_low"}).assign(t=lambda x: x["t_prev"] - 1)[["시도", "t", "next_low"]]
    pj = stt.merge(nxt, on=["시도", "t"], how="left")
    pj = pj[pj["low"] & pj["next_low"].notna()]
    pers = pj.groupby("시도").agg(분모=("low", "size"),
                                 분자=("next_low", lambda s: int(s.astype(bool).sum()))).reset_index()
    pers["지속률"] = pers["분자"] / pers["분모"] * 100

    # Step 3: 원척도 로지스틱 모형 + 기온 시나리오
    X = np.column_stack([np.ones(len(m)), m[W].to_numpy(), np.log(m["상대매장지수"])])
    b = logit_fit(X, m["저소비"].to_numpy(float))
    Xf = X.copy()
    Xf[:, 1] += delta
    m["p0"], m["p1"] = 1 / (1 + np.exp(-(X @ b))), 1 / (1 + np.exp(-(Xf @ b)))
    m["cold"] = m["평균기온"] < cold

    def summ(q):
        c = q[q["cold"]] if q["cold"].any() else q
        return pd.Series({"한랭기관측수": int(q["cold"].sum()),
                          "한랭기저소비빈도": q.loc[q["cold"], "저소비"].mean() * 100 if q["cold"].any() else 0.0,
                          "기준위험": c["p0"].mean() * 100, "시나리오위험": c["p1"].mean() * 100})

    reg = m.groupby("시도")[["cold", "저소비", "p0", "p1"]].apply(summ).reset_index()
    reg["위험감소폭"] = (reg["기준위험"] - reg["시나리오위험"]).round(2)
    reg = reg.merge(pers.rename(columns={"지속률": "저소비지속률"}), on="시도", how="left")
    reg = reg.fillna({"저소비지속률": 0, "분모": 0, "분자": 0})
    s01 = lambda x: (x - x.min()) / (x.max() - x.min()) if x.max() > x.min() else x * 0 + 0.5
    reg["위험점수"] = ((0.5 * s01(reg["저소비지속률"]) + 0.5 * s01(reg["한랭기저소비빈도"])) * 100).round(1)
    reg["위험잔존"] = reg["위험감소폭"] <= reg["위험감소폭"].median() if delta != 0 else False
    reg = reg.sort_values(["위험점수", "저소비지속률"], ascending=False).reset_index(drop=True)

    return {"df": df, "coef": coef, "monthly": monthly, "pers": pers, "reg": reg,
            "cold_rate": df.loc[df["평균기온"] < cold, "저소비"].mean() * 100,
            "warm_rate": df.loc[df["평균기온"] >= cold, "저소비"].mean() * 100,
            "t_low": df.loc[df["저소비"] == 1, "평균기온"].mean(), "t_norm": df.loc[df["저소비"] == 0, "평균기온"].mean()}


# ---------------------------------------------------------------- 단계별 화면
def step0(a, cut, raw_shape):
    with step_box("Step 0. 데이터 개요 및 분석 기준 정의"):
        html("<div class='grid-2'>"
             "<div class='def-box'><h5>1) 평년 대비 생수 소비 지수란?</h5>"
             "<p style='margin-bottom:4px'>지역마다 인구수와 매장 규모가 달라 생수 매출액(원)을 그대로 비교하면 대도시가 항상 높게 나타납니다. "
             "이를 공정하게 비교하기 위해 각 지역의 전체 기간 평균 매출을 100으로 두고, 특정 연월의 매출이 평소 대비 어느 수준인지 비율로 환산한 지표입니다.</p>"
             "<div class='formula-tag'>평년 대비 생수 소비 지수 = (해당 월 생수매출 ÷ 지역 전체 평균 매출) × 100</div></div>"
             "<div class='def-box warm'><h5>2) 저소비(음수부족)의 정의</h5>"
             f"<p style='margin-bottom:4px'>각 지역별로 계산한 평년 대비 생수 소비 지수를 크기순으로 나열했을 때, <b>하위 {cut}% 이하</b>에 해당하는 달을 "
             f"'저소비(음수부족)' 상태로 정의합니다. 지수 100 미만은 평소 평균보다 생수를 덜 구매한 달을 뜻하며, 하위 {cut}% 기준은 평년 대비 소비 위축이 "
             "뚜렷한 시기를 걸러내기 위한 기준선입니다.</p>"
             f"<div class='formula-tag warm'>저소비(음수부족) = 지역별 평년 대비 생수 소비 지수 하위 {cut}% 이하인 달</div></div></div>")
        c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
        with c1:
            html("<h5 class='sub-title' style='margin-top:18px'>0-1. 분석 데이터셋 미리보기 (무작위 5행)</h5>"
                 f"<div class='dim-row'><span class='dim-chip'>원본 CSV 총 <b>{raw_shape[0]:,}</b>행 × <b>{raw_shape[1]}</b>열</span>"
                 f"<span class='dim-chip'>분석에 사용 <b>{len(a['df']):,}</b>행</span></div>")
        with c2:
            if st.button("↻ 다른 랜덤 5행 보기", key="d1_resample"):
                st.session_state["d1_seed"] = int(np.random.randint(1e9))
        s = a["df"].sample(5, random_state=st.session_state.get("d1_seed", 7))
        show = pd.DataFrame({
            "시도": s["시도"], "연월(ym)": s["ym"].astype(str), "평균기온(°C)": [f"{v:.2f}" for v in s["평균기온"].round(2)],
            "폭염일수(일)": [f"{v:.2f}" for v in s["폭염일수"].round(1)], "평균습도(%)": [f"{v:.2f}" for v in s["평균습도"].round(1)],
            "생수매출(원)": [f"{v:,.0f}" for v in s["생수매출"]], "평년 대비 소비지수": [f"{v:.2f}" for v in s["상대소비지수"].round(1)],
            "소비상태 판정": ["<span class='pill pill-low'>음수부족(저소비)</span>" if v else "<span class='pill pill-ok'>정상소비</span>"
                        for v in s["저소비"]]})
        table(show, center=True)


def step1(a, cold):
    with step_box("Step 1. 어떤 변수가 중요했을까?"):
        lead_line("<b>기온, 폭염, 습도 중 어떤 기상 요인이 저소비에 가장 큰 영향을 주는지 확인합니다.</b> (지역별 평년 대비 상대매장지수를 통제변수로 보정)")
        c = a["coef"].copy()
        c["라벨"] = [f"<b>{v}</b><br>({'클수록 위험↓' if e < 0 else '클수록 위험↑'})" for v, e in zip(c["변수"], c["효과크기"])]
        c = c.loc[c["효과크기"].abs().sort_values().index]
        lim = c["효과크기"].abs().max() * 1.35
        with chart_card("1-1. 어떤 기상 요인이 저소비에 가장 큰 영향을 줄까? (로지스틱 회귀계수)"):
            html("<p class='help-block' style='margin:0'>← 왼쪽: 저소비 위험 감소 | 오른쪽: 저소비 위험 증가 → (막대가 길수록 영향이 큼)</p>")
            fig = go.Figure(go.Bar(x=c["효과크기"], y=c["라벨"], orientation="h", width=0.6,
                                   marker_color=["#D2691E" if v > 0 else G700 for v in c["효과크기"]],
                                   text=[f"{v:+.2f}" for v in c["효과크기"]], textposition="outside",
                                   textfont=dict(color=INK, size=13), hovertemplate="%{x:+.3f}<extra></extra>"))
            fig.add_vline(x=0, line_dash="dash", line_color=MUTED)
            fig.update_xaxes(range=[-lim, lim], dtick=0.25, tickformat=".2f", title="영향 크기 (log 로지스틱 회귀계수)")
            fig.update_yaxes(showgrid=False)
            chart(base_layout(fig, 340, legend=False))
        note_small("읽는 법: 막대가 왼쪽(←)이면 그 요인이 클수록 저소비 위험이 줄고, 오른쪽(→)이면 위험이 커집니다. 지역 내 월별 매장 변동(상대매장지수)을 "
                   "통제하고 기상 요인을 표준화했기 때문에 막대 길이로 영향의 크기를 비교할 수 있습니다.")
        top = a["coef"].loc[a["coef"]["효과크기"].abs().idxmax()]
        top_dir = "클수록 저소비 위험이 줄어듭니다(= 작을수록 위험이 커집니다)" if top["효과크기"] < 0 else "클수록 저소비 위험이 커집니다"
        rows = [f"<b>가장 영향이 큰 요인:</b> <b>{top['변수']}</b>입니다. {top['변수']}이(가) {top_dir}.",
                f"<b>실제 평균기온 비교:</b> 저소비 상태의 평균기온은 <b>{r1(a['t_low'])}°C</b>, 정상소비 상태는 <b>{r1(a['t_norm'])}°C</b>입니다.",
                f"<b>한랭기 기준:</b> 평균기온이 <b>{cold}°C 미만</b>인 달의 저소비 비율은 <b>{a['cold_rate']:.1f}%</b>, {cold}°C 이상인 달은 "
                f"<b>{a['warm_rate']:.1f}%</b>입니다. Step 3에서는 이 기준 미만을 '한랭기'로 봅니다."]
        if top["변수"] == "평균기온" and top["효과크기"] < 0:
            rows.append("<b>시사점:</b> 사람들은 더울 때만 물 부족을 걱정하기 쉽지만, 실제 저소비는 <b>기온이 낮은 시기</b>에 몰립니다. <br>"
                        "따라서 음수량 증진 캠페인은 한여름보다 <b>기온 하강기·한랭기</b>에 초점을 맞출 필요가 있습니다.")
        rows.append("<b>해석상 유의점:</b> 날씨와 저소비 사이의 <b>연관성</b>을 보여 주는 결과이며, 날씨가 원인이라고 단정하는 것은 아닙니다."
                    "<br>지역 생수 매출 기반 지표이므로 개인의 실제 수분 섭취량을 직접 측정한 값도 아닙니다.")
        insight_callout("Step 1 핵심 발견: 어떤 변수가 중요했을까?", rows,
                        "<b>→ Step 2:</b> 그렇다면 실제로 저소비는 어느 달에 몰리고, 어느 지역에서 이어질까요?")


def step2(a):
    with step_box("Step 2. 저소비는 언제 집중되고, 어느 지역에서 오래 가는가?"):
        link_sentence("<b>Step 1 → 2 연결:</b> 추운 날씨가 저소비의 핵심 조건이라면, 실제 데이터에서도 추운 달에 저소비가 몰리는지, "
                      "그리고 한 번 시작되면 다음 달까지 이어지는 지역은 어디인지 확인합니다.")
        lead_line("<b>월별 발생 비율</b>로 저소비가 집중되는 시기를, <b>연속 저소비 지속률</b>로 일시적 현상이 아니라 반복되는 지역을 가려냅니다.")
        html("<div class='fraction-box'><span>저소비 지속률 (%) =</span><div class='fraction'>"
             "<span class='num'>이번 달이 저소비이면서, 바로 다음 달도 연속으로 저소비인 개월 수</span>"
             "<span class='den'>이번 달이 저소비이면서, 바로 다음 달 데이터가 존재하는 개월 수</span></div><span>× 100</span></div>")
        mo, pe = a["monthly"], a["pers"].sort_values("지속률")
        left, right = st.columns(2, gap="medium")
        with left, chart_card("2-1. 언제 많이 생기나? (월별 저소비 발생 비율)"):
            html("<p class='help-block' style='margin:0'>각 월의 지역·연도 관측치 중 저소비 상태의 비율 (진한 막대: 가장 높은 달)</p>")
            top = mo["저소비발생률"].max()
            fig = go.Figure(go.Bar(x=[f"{m}월" for m in mo["월"]], y=mo["저소비발생률"], width=0.68,
                                   marker_color=[G900 if v == top else G300 for v in mo["저소비발생률"]],
                                   text=[f"{r1(v)}%" for v in mo["저소비발생률"]], textposition="outside",
                                   textfont=dict(color=INK, size=11), hovertemplate="%{x}: %{y:.1f}%<extra></extra>"))
            fig.update_yaxes(range=[0, top * 1.2], title="저소비 발생 비율 (%)")
            fig.update_xaxes(showgrid=False)
            chart(base_layout(fig, 340, legend=False))
        with right, chart_card("2-2. 어디서 오래 가나? (지역별 저소비 지속률)"):
            html("<p class='help-block' style='margin:0'>저소비 월 중 다음 달에도 저소비가 이어진 비율 (괄호: 이어진 건수/전체 건수)</p>")
            top = pe["지속률"].max()
            fig = go.Figure(go.Bar(x=pe["지속률"], y=pe["시도"], orientation="h", width=0.68,
                                   marker_color=[AMBER_D if v == top else "#E3B86E" for v in pe["지속률"]],
                                   text=[f"{r1(v)}% ({n}/{d}건)" for v, n, d in zip(pe["지속률"], pe["분자"], pe["분모"])],
                                   textposition="outside", textfont=dict(color=INK, size=10.5),
                                   hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
            fig.update_xaxes(range=[0, top * 1.4], title="다음 달 연속 저소비 비율 (%)")
            fig.update_yaxes(showgrid=False)
            chart(base_layout(fig, 340, legend=False))
        pk = mo.loc[mo["저소비발생률"].idxmax()]
        pr = a["pers"].sort_values("지속률", ascending=False).iloc[0]
        insight_callout("Step 2 핵심 발견: 저소비가 몰리는 시기와 이어지는 지역", [
            f"<b>집중 관리 시기:</b> step1의 발견과 같이 한랭기에 저소비가 몰리는 경향이 있습니다. <br> 그중 <b>{int(pk['월'])}월</b>이 "
            f"<b>{r1(pk['저소비발생률'])}%</b>로 가장 높아, 수분 섭취 안내와 생수 접근성 점검의 우선 기간으로 고려할 수 있습니다.",
            f"<b>집중 관리 지역:</b> <b>{pr['시도']}</b>의 다음 달 연속 저소비 지속률이 <b>{r1(pr['지속률'])}%</b>"
            f"({int(pr['분자'])}/{int(pr['분모'])}건)로 가장 높습니다.",
            "<b>해석상 유의점:</b> 건수가 적은 지역은 우연의 영향이 클 수 있으므로 괄호와 건수를 확인하세요."],
            "<b>→ Step 3:</b> 한랭기에 저소비가 잦고 오래 이어지는 지역의 개입 우선순위를 정하고, 기온이 변해도 저소비 위험이 잘 줄지 않는 지역을 점검합니다.")


def _lerp(c1, c2, t):
    c1, c2 = [int(c1[i:i + 2], 16) for i in (1, 3, 5)], [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(c1, c2))


def korea_map(reg, delta):
    """시도 경계를 직접 그린 지도 (외부 지도 서버 없이). 색: 위험 감소폭, 중앙값 = 연한 색."""
    geo = load_geo()
    r = reg.set_index("시도")
    mid, lo, hi = r["위험감소폭"].median(), r["위험감소폭"].min(), r["위험감소폭"].max()

    def color(v):
        if v <= mid:
            return _lerp("#B2182B", "#FBEBD3", 0 if mid == lo else (v - lo) / (mid - lo))
        return _lerp("#FBEBD3", G700, 0 if hi == mid else (v - mid) / (hi - mid))

    fig = go.Figure()
    for f in geo["features"]:
        name = f["properties"]["name"].replace("세종특별자치시", "세종특별시")
        v = r["위험감소폭"].get(name)
        fill = color(v) if v is not None else "#EEF2EF"
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        xs, ys = [], []
        for poly in polys:
            ring = poly[0]
            xs += [c[0] for c in ring] + [None]
            ys += [c[1] for c in ring] + [None]
        tip = f"{name}<br>위험 변화 {-v:+.2f}%p" if v is not None else f"{name}<br>매출 자료 없음"
        fig.add_trace(go.Scatter(x=xs, y=ys, fill="toself", fillcolor=fill, mode="lines", line=dict(color="#2B3A32", width=0.8),
                                 hoverinfo="text", text=tip, hoveron="fills", showlegend=False))
    cent = {"서울특별시": (126.98, 37.66), "부산광역시": (129.22, 35.02), "대구광역시": (128.60, 35.88), "인천광역시": (126.15, 37.45),
            "광주광역시": (126.82, 35.18), "대전광역시": (127.38, 36.22), "울산광역시": (129.52, 35.56), "경기도": (127.42, 37.18),
            "강원도": (128.25, 37.82), "충청북도": (127.78, 36.85), "충청남도": (126.52, 36.62), "전라북도": (127.12, 35.82),
            "전라남도": (126.65, 34.72), "경상북도": (128.68, 36.55), "경상남도": (128.28, 35.25), "제주특별자치도": (126.53, 33.48)}
    q = r[r.index.isin(cent)]
    for s_, v in zip(q.index, q["위험감소폭"]):
        fig.add_annotation(x=cent[s_][0], y=cent[s_][1], text=f"<b>{SHORT[s_]}</b><br><b>{-v:+.1f}%p</b>", showarrow=False,
                           font=dict(size=11, color="#111111"), bgcolor="rgba(255,255,255,0.82)", bordercolor="#888",
                           borderwidth=0.6, borderpad=2)
    # 색 범례 (가로 막대)
    fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", showlegend=False, hoverinfo="skip",
                             marker=dict(colorscale=[[0, "#B2182B"], [0.5 if hi == lo else (mid - lo) / (hi - lo), "#FBEBD3"], [1, G700]],
                                         cmin=lo, cmax=hi, color=[lo], showscale=True,
                                         colorbar=dict(title=dict(text="위험 감소폭 (%p)", side="right", font=dict(size=11)),
                                                       orientation="h", x=0.5, xanchor="center", y=-0.02, yanchor="top",
                                                       len=0.6, thickness=10, tickfont=dict(size=10)))))
    fig.update_xaxes(visible=False, range=[125.6, 129.9])
    fig.update_yaxes(visible=False, range=[33.1, 38.7], scaleanchor="x", scaleratio=1.2)
    base_layout(fig, 560, legend=False).update_layout(margin=dict(l=0, r=0, t=6, b=50))
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(showgrid=False, zeroline=False)
    return fig


def step3(a, cold, delta):
    reg = a["reg"]
    with step_box("Step 3. 어디부터 개입할까? (고위험 지역 선정과 기온 시나리오 점검)"):
        link_sentence("<b>Step 2 → 3 연결:</b> 지역 개입 순위는 고정되어 있습니다. 그렇다면 기온이 변했을 때 저소비 위험이 어떻게 "
                      "달라지는지는 시뮬레이터로 점검합니다.")
        html("<div class='grid-2'>"
             "<div class='fraction-box'><div class='fb-note'>① 개입 우선순위 점수 정의식 (3-1 기준)</div><span>점수 = ( 지속률 정규화 × 0.5 + </span>"
             "<div class='fraction'><span class='num'>저소비 발생 개월 수</span><span class='den'>한랭기 전체 개월 수</span></div>"
             "<span>× 100 정규화 × 0.5 ) × 100</span></div>"
             "<div class='fraction-box warm'><div class='fb-note'>② 기온 시나리오 위험 변화 정의식 (3-2 기준)</div>"
             "<span>위험 변화(%p) = P(저소비 | 기온 + Δ°C) − P(저소비 | 현재 기온)</span>"
             "<div class='fb-foot'>※ 예측 확률 P는 <b>ln(P / (1−P)) = β₀ + β₁평균기온 + β₂폭염일수 + β₃평균습도 + β₄ln(상대매장지수)</b> 로 추정</div></div></div>")
        left, right = st.columns(2, gap="medium")
        with left, chart_card("3-1. 결론: 캠페인 개입 우선순위 (위쪽일수록 시급)"):
            r = reg.iloc[::-1]
            fig = go.Figure(go.Bar(x=r["위험점수"], y=r["시도"], orientation="h", width=0.72,
                                   marker=dict(color=r["위험점수"], colorscale=[[0, "#F3D9A4"], [1, RED]]),
                                   text=[f"{r1(v)}점" for v in r["위험점수"]], textposition="outside",
                                   textfont=dict(color=INK, size=12), hovertemplate="%{y}: %{x}점<extra></extra>"))
            fig.update_xaxes(range=[0, r["위험점수"].max() * 1.18], title="개입 우선순위 점수 (0~100, 지역 간 상대평가)")
            fig.update_yaxes(showgrid=False, tickfont=dict(color=INK, size=12))
            chart(base_layout(fig, 560, legend=False))
        with right, chart_card("3-2. 점검: 기온 변화 시 지역별 위험 변화는?"):
            html(f"<p style='margin:6px 0 0;text-align:center;font-size:14px;font-weight:700;color:var(--g900)'>기온 {delta:+.1f}°C 시 한랭기 저소비 위험 변화 (%p)</p>"
                 "<p class='help-block' style='margin:2px 0 0 !important;text-align:center;font-size:11.5px'>" + (
                "빨간색 = 기온이 올라도 위험이 덜 줄어드는 지역 | 초록색 = 기온 상승으로 위험이 크게 줄어드는 지역" if delta >= 0 else
                "빨간색 = 기온 하강 시 위험이 크게 늘어나는 지역 | 초록색 = 위험 증가폭이 상대적으로 작은 지역") + "</p>")
            chart(korea_map(reg, delta))

        top3, top, low = reg.head(3), reg.iloc[0], reg.iloc[-1]
        least = reg.loc[reg["위험감소폭"].idxmin()]
        top_txt = ", ".join(f"{s}({r1(v)}점)" for s, v in zip(top3["시도"], top3["위험점수"]))
        persist = (f"지속률 {r1(top['저소비지속률'])}%, {int(top['분자'])}/{int(top['분모'])}건" if top["분모"] > 0
                   else "지속률을 계산할 건수 부족")
        resid = top3[top3["위험잔존"]]
        if delta == 0:
            scen = "<b>기온 시나리오:</b> 기온 변화폭이 0°C라 비교할 변화가 없습니다. 사이드바에서 변화폭을 조절해 보세요."
        elif delta < 0:
            scen = (f"<b>기온 하강 시나리오 ({delta:+.1f}°C):</b> 기온이 더 떨어지면 한랭기 저소비 위험이 전반적으로 증가합니다. "
                    f"특히 위험이 가장 크게 높아지는 지역은 <b>{least['시도']}</b>({-least['위험감소폭']:+.1f}%p)로, 한파·기온 급강하 시 선제적 음수 캠페인이 필요합니다.")
        elif len(resid):
            scen = (f"<b>기온이 올라도 해결되기 어려운 우선 지역:</b> 상위 3곳 중 <b>{', '.join(resid['시도'])}</b>은(는) 기온이 +{delta:g}°C 올라도 "
                    "한랭기 저소비 위험이 상대적으로 덜 줄어듭니다. 기다려서는 해결되기 어려워 캠페인이 특히 필요합니다. "
                    f"위험이 가장 덜 줄어드는 지역은 <b>{least['시도']}</b>({-least['위험감소폭']:+.1f}%p)입니다.")
        else:
            scen = (f"<b>기온 시나리오:</b> 상위 3곳은 기온이 +{delta:g}°C 오르면 위험이 상대적으로 크게 줄어드는 편입니다. 그래도 한랭기에는 저소비가 "
                    f"여전히 잦으므로 한랭기 중심 캠페인이 필요합니다. 위험이 가장 덜 줄어드는 지역은 <b>{least['시도']}</b>({-least['위험감소폭']:+.1f}%p)입니다.")
        insight_callout("Step 3 핵심 결과: 어디부터 개입할까", [
            f"<b>우선 개입 지역(상위 3곳):</b> {top_txt}. 1위 <b>{top['시도']}</b>는 한랭기 저소비 빈도 {r1(top['한랭기저소비빈도'])}%, "
            f"{persist}로 한랭기에 저소비가 잦고 오래 이어지는 지역입니다.",
            scen,
            f"<b>개입 시기:</b> 평균기온 {cold}°C 미만의 한랭기 중, Step 2에서 저소비가 기준선을 넘어 몰린 달에 집중하는 것이 효율적입니다.",
            f"<b>상대적으로 낮은 우선순위:</b> <b>{low['시도']}</b>({r1(low['위험점수'])}점). 분석 지역 안에서의 상대 순위이며 관리가 불필요하다는 뜻은 아닙니다.",
            "<b>해석상 유의점:</b> 저소비는 지역별 하위 구간으로 정의되어 전국 전체 저소비 비율은 정의상 거의 일정합니다. 따라서 기온 시나리오는 지역 간 "
            "<b>상대 비교</b>로 읽어야 합니다. 시나리오는 Step 1 로지스틱 회귀모형(상대매장지수 통제)에서 평균기온만 Δ°C 이동해 계산했고, "
            "폭염일수·습도·상대매장지수는 그대로 두었습니다. 지속률은 건수가 적은 지역에서 우연의 영향이 클 수 있으며, 점수는 개인의 탈수나 "
            "건강 위험도를 의미하지 않습니다."])


# ---------------------------------------------------------------- 화면
def reset():
    for k, v in DEFAULTS.items():
        st.session_state[k] = v


def render():
    for k, v in DEFAULTS.items():
        st.session_state.setdefault(k, v)
    hero("연구 목표", "물을 덜 마시는 지역과 시기를 찾습니다.",
         "전국 시도별 생수 소비 지수(지역 평년 대비)와 기상 데이터를 결합해, 생수 소비가 평소보다 크게 낮은 상태(저소비)를 "
         "'음수량 부족'으로 보고 아래 3단계로 분석합니다.",
         [("1", "어떤 변수가 중요했을까?", "저소비가 생기는 기상 조건 확인"),
          ("2", "언제·어디서 반복되나?", "저소비가 몰리는 달과 이어지는 지역 확인"),
          ("3", "어디부터 개입할까?", "고위험 지역 선정 + 기온 시나리오 점검")], tab="data1", step_offset=1)
    kpi_slot = st.empty()

    left, right = shell(side=True)
    with left, control_panel("슬라이더를 조절하면 모든 분석 결과가 바로 갱신됩니다."):
        cp_group("1. 저소비(음수부족) 기준 설정")
        cut = st.slider("지역 평년 대비 하위 몇 %를 저소비로 정의할까요?", 15, 45, step=5, format="%d%%", key="d1_cut")
        ticks(range(15, 50, 5))
        cp_group("2. 한랭기 기준 및 기온 시나리오")
        cold = st.slider("한랭기 기준 (평균기온이 이 값 미만인 달):", 5, 20, step=1, format="%d°C", key="d1_cold")
        ticks([5, 7, 9, 11, 13, 15, 17, 19, 20])
        delta = st.slider("평균기온 변화폭 (Δ°C):", -10.0, 10.0, step=0.5, format="%.1f°C", key="d1_delta")
        ticks(range(-10, 11, 2))
        st.button("기본값으로 되돌리기", on_click=reset, key="d1_reset")

    a = analysis(cut, cold, delta)
    _, raw_shape = load_raw()
    low_n = int(a["df"]["저소비"].sum())
    with kpi_slot.container():
        kpi_strip([dict(label="분석 표본 수", value=f"{len(a['df']):,}", unit="개", sub="시도별 월 단위 관측치"),
                   dict(label="분석 시도", value=a["df"]["시도"].nunique(), unit="개",
                        sub=f"전국 17개 시도 중 {a['df']['시도'].nunique()}곳"),
                   dict(label="저소비 표본", value=low_n, unit="개", sub=f"전체 표본의 {r1(low_n / len(a['df']) * 100)}%"),
                   dict(label="저소비 기준", pre="하위", value=cut, unit="% 이하", sub="지역 평년 대비 소비지수 기준")])

    with right:
        i = steps(["데이터 개요 및 분석 기준", "중요 변수 탐색", "계절성 및 지속성", "개입 우선순위 및 시나리오"],
                  key="step_data1", start=0)
        [lambda: step0(a, cut, raw_shape), lambda: step1(a, cold), lambda: step2(a), lambda: step3(a, cold, delta)][i]()
