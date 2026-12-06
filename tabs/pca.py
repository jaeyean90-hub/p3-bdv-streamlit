"""PCA | 신발 이미지: 픽셀 PCA vs 에지 PCA.

팀 Shiny 앱 PCA 탭(유이경 담당)의 구성·문구를 그대로 따른다.
PCA·교차검증은 팀원의 precompute.R 결과(data/*.rds)를 tools/export_pca.py로 옮긴 data/pca/를 읽기만 한다.
사진 전처리(64×64 흑백)와 에지 특징(8×8칸 × 방향 12개 = 768개)은 Shiny의 R 코드를 그대로 옮겼다.
"""
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from PIL import Image
from plotly.subplots import make_subplots

from tabs.style import (G900, base_layout, chart, control_panel, cp_group, expl, help_block, hero, html, kpi_strip, panel,
                        shell, steps, table, why)

D = Path(__file__).resolve().parents[1] / "data" / "pca"
PIX, EDGE = "#2F6F94", "#D2691E"
CAT_COL = {"Boots": "#00462A", "Sandals": "#D2691E", "Shoes": "#2F6F94", "Slippers": "#8E5BA8"}
CELL, BINS = 8, 12


# ---------------------------------------------------------------- 데이터
@st.cache_resource
def load():
    p, e = np.load(D / "pixel.npz"), np.load(D / "edge.npz")
    pr = np.load(D / "preds.npz")
    d = {
        "mu": p["mu"].astype(float), "V": p["V"].astype(float), "S": p["S"].astype(float),
        "ve": p["ve"], "cumve": p["cumve"],
        "mu_h": e["mu"].astype(float), "VE": e["V"].astype(float), "Z": e["Z"].astype(float),
        "ve_e": e["ve"], "cumve_e": e["cumve"],
        "X": np.load(D / "images.npz")["X"],
        "meta": pd.read_csv(D / "meta.csv"),
        "curve": pd.read_csv(D / "curve.csv"),
        "G": [int(g) for g in pr["G"]], "lv": [str(s) for s in pr["lv"]],
        "preds": {"픽셀 PCA": pr["pixel"], "에지 PCA": pr["edge"]},
        "k90": json.load(open(D / "summary.json")),
        "our_meta": pd.read_csv(D / "our_shoes_meta.csv"),
        "sc_meta": pd.read_csv(D / "selfcheck" / "labels.csv"),
    }
    cat = d["meta"]["category"].to_numpy()
    d["sep_pix"], d["sep_edge"] = eta2(d["S"], cat), eta2(d["Z"], cat)
    d["rule"] = {m: rule_of(d["curve"][d["curve"]["method"] == m]) for m in ["픽셀 PCA", "에지 PCA"]}
    return d


def eta2(sc, cat, n=20):
    """PC별 카테고리 구분력: 그 PC 점수의 변동 중 카테고리 차이로 설명되는 비율 (에타 제곱)."""
    sc = sc[:, :n]
    grand = sc.mean(0)
    tot = ((sc - grand) ** 2).sum(0)
    between = sum((cat == c).sum() * (sc[cat == c].mean(0) - grand) ** 2 for c in np.unique(cat))
    return between / tot


def rule_of(df):
    """최고 정확도에서 표준오차 한 칸 안으로 들어오는 가장 작은 K."""
    df = df.sort_values("K").reset_index(drop=True)
    b = df["mean"].idxmax()
    i = df.index[df["mean"] >= df.loc[b, "mean"] - df.loc[b, "se"]][0]
    return {"best_K": int(df.loc[b, "K"]), "best": df.loc[b, "mean"], "best_se": df.loc[b, "se"],
            "K": int(df.loc[i, "K"]), "acc": df.loc[i, "mean"]}


def k_txt(k):
    return ">300" if k is None else str(k)


# ---------------------------------------------------------------- 사진 → 숫자
def hog_features(v):
    """에지 특징: 64×64를 8×8칸으로 나눠 칸마다 윤곽 방향(12개)별 세기를 센 768개 숫자."""
    m = v.reshape(64, 64)
    gx, gy = np.zeros((64, 64)), np.zeros((64, 64))
    gx[:, 1:63] = m[:, 2:] - m[:, :-2]
    gy[1:63, :] = m[2:, :] - m[:-2, :]
    mag = np.sqrt(gx ** 2 + gy ** 2)
    b = np.minimum(np.floor((np.arctan2(gy, gx) % np.pi) / np.pi * BINS), BINS - 1).astype(int)
    r, c = np.indices((64, 64))
    cell = (r // CELL) * (64 // CELL) + c // CELL
    h = np.sqrt(np.bincount((cell * BINS + b).ravel(), weights=mag.ravel(), minlength=(64 // CELL) ** 2 * BINS))
    return h / np.sqrt((h ** 2).sum() + 1e-9)


def preprocess_photo(file):
    """사진 → 64×64 흑백 4,096개 숫자: 흰 배경 → 흑백 → 가장자리 색으로 정사각형 → 64×64 → 밝기 0~255로 늘리기."""
    im = Image.open(file)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, "white")
        im = Image.alpha_composite(bg, im)
    im = im.convert("L")
    im.thumbnail((512, 512), Image.LANCZOS)
    a = np.asarray(im, dtype=float)
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    s = max(im.size)
    sq = Image.new("L", (s, s), int(round(np.median(border))))
    sq.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
    m = np.asarray(sq.resize((64, 64), Image.LANCZOS), dtype=float)
    lo, hi = m.min(), m.max()
    if hi > lo:
        m = (m - lo) / (hi - lo) * 255
    return m.ravel()


def photo_input(d, key):
    """입력 사진 고르기 (Shiny의 입력 방식 4가지와 동일). 반환: (4,096개 숫자, 설명, 정답 카테고리)."""
    src = st.radio("입력 방식", ["카탈로그 id", "selfcheck", "our_shoes", "업로드"], key=f"{key}_src")
    if src == "카탈로그 id":
        cid = st.number_input("id (1~2000)", 1, 2000, 1, key=f"{key}_cid")
        return d["X"][cid - 1].astype(float), f"카탈로그 {cid}번", d["meta"]["category"][cid - 1]
    if src == "selfcheck":
        sm = d["sc_meta"]
        f = st.selectbox("파일", sm["photo"], key=f"{key}_sc")
        return preprocess_photo(D / "selfcheck" / f), f, sm.set_index("photo").loc[f, "category"]
    if src == "our_shoes":
        om = d["our_meta"]
        f = st.selectbox("파일", om["filename"], key=f"{key}_os",
                         format_func=lambda x: f"{x} ({om.set_index('filename').loc[x, 'member']})")
        return preprocess_photo(D / "our_shoes" / f), f, om.set_index("filename").loc[f, "category"]
    up = st.file_uploader("JPG / PNG", type=["jpg", "jpeg", "png"], key=f"{key}_up")
    if up is None:
        help_block("사진을 올리기 전에는 카탈로그 1번 사진을 씁니다.")
        return d["X"][0].astype(float), "카탈로그 1번", d["meta"]["category"][0]
    return preprocess_photo(up), up.name, None


def to_img(v, size=220):
    m = np.clip(v, 0, 255).reshape(64, 64).astype(np.uint8)
    return Image.fromarray(m).resize((size, size), Image.NEAREST)



# ---------------------------------------------------------------- ① K 선택
def section_k(d, x, K):
    why("K 선택: PC를 몇 개 쓰면 충분할까?",
        "<b>핵심: </b>픽셀 PCA: 사진의 밝기(64×64 = 4,096개 숫자)로 만든 PCA. "
        "에지 PCA: 사진의 윤곽 정보(칸마다 윤곽의 방향과 세기, 768개 숫자)로 만든 PCA.")
    with panel("Scree plot과 누적 설명 분산"):
        fig = make_subplots(rows=1, cols=2, subplot_titles=("Scree plot (앞 30개)", "누적 설명 분산"), horizontal_spacing=0.1)
        kk = np.arange(1, 31)
        for ve, cum, nm, col, sym in [(d["ve"], d["cumve"], "픽셀 PCA", PIX, "circle"),
                                      (d["ve_e"], d["cumve_e"], "에지 PCA", EDGE, "triangle-up")]:
            fig.add_trace(go.Scatter(x=kk, y=100 * ve[:30], mode="lines+markers", name=nm, line=dict(color=col),
                                     marker=dict(symbol=sym), hovertemplate="PC%{x}: %{y:.2f}%<extra>" + nm + "</extra>"), 1, 1)
            fig.add_trace(go.Scatter(x=np.arange(1, 301), y=100 * cum, mode="lines", line=dict(color=col, width=2.5),
                                     showlegend=False, hovertemplate="K=%{x}: %{y:.1f}%<extra>" + nm + "</extra>"), 1, 2)
            fig.add_trace(go.Scatter(x=[K], y=[100 * cum[K - 1]], mode="markers", marker=dict(color=col, size=13),
                                     showlegend=False, hoverinfo="skip"), 1, 2)
        for h in (80, 90, 95):
            fig.add_hline(y=h, line_dash="dot", line_color="#8A9A91", row=1, col=2)
        fig.update_xaxes(title_text="PC 번호", row=1, col=1)
        fig.update_xaxes(title_text="사용한 PC 수 K", row=1, col=2)
        fig.update_yaxes(title_text="설명 분산 비율 (%)", row=1, col=1)
        fig.update_yaxes(title_text="누적 설명 분산 (%)", range=[0, 100], row=1, col=2)
        fig.update_annotations(font=dict(color=G900, size=14))
        chart(base_layout(fig, 340))
        html(f"<p style='margin:4px 0 0;color:var(--ink2);font-size:14px'>K = {K} : 누적 설명 분산 픽셀 {100 * d['cumve'][K - 1]:.1f}% / "
             f"에지 {100 * d['cumve_e'][K - 1]:.1f}% &nbsp; | &nbsp; 90%에 필요한 K: 픽셀 {k_txt(d['k90']['pixel_k90'])} / 에지 {k_txt(d['k90']['edge_k90'])}</p>")
        expl("Scree plot: PC마다 설명하는 분산 비율. 앞쪽 몇 개 PC에 분산이 몰리고 이후 급격히 줄어듦.",
             "누적 설명 분산: K개를 쓸 때 원본 정보를 몇 % 보존하는지. 같은 K에서 위에 있는 쪽이 더 많이 보존.")
    with panel("원본 vs 픽셀 PCA 복원"):
        z = (x - d["mu"]) @ d["V"][:, :K]
        xhat = d["mu"] + d["V"][:, :K] @ z
        _, a, b, _ = st.columns([1, 2, 2, 1])
        a.image(to_img(x), caption="원본")
        b.image(to_img(xhat), caption=f"픽셀 PCA 복원, K = {K}")
        expl("K를 늘릴수록 흐릿한 덩어리에서 뚜렷한 신발 모양으로 복원됨 (평균 + 점수 × eigenshoe).",
             "에지 PCA의 입력은 윤곽 방향 숫자라 사진으로 되돌릴 수 없어서, 에지 쪽은 위 그래프의 '남는 정보'로 비교.")


# ---------------------------------------------------------------- ② PC 해석
def section_m(d, x, name):
    why("PC 해석: PC 축은 무엇을 담을까?",
        "픽셀 PCA와 에지 PCA가 각각 어떤 정보를 축으로 삼는지, 그리고 그 축이 카테고리를 얼마나 가르는지 확인합니다.")
    with panel("PC 축은 무엇을 담나: 픽셀 eigenshoe vs 에지 PC"):
        titles = [f"픽셀 PC{k} ({100 * d['ve'][k - 1]:.1f}%)" for k in (1, 2, 3)] + \
                 [f"에지 PC{k} ({100 * d['ve_e'][k - 1]:.1f}%)" for k in (1, 2, 3)]
        fig = make_subplots(rows=2, cols=3, subplot_titles=titles, vertical_spacing=0.1, horizontal_spacing=0.04)
        g = 64 // CELL
        for k in range(3):
            v = d["V"][:, k].reshape(64, 64)
            lim = np.abs(v).max()
            fig.add_trace(go.Heatmap(z=v, zmin=-lim, zmax=lim, showscale=False, hoverinfo="skip",
                                     colorscale=[[0, PIX], [0.5, "#FFFFFF"], [1, EDGE]]), 1, k + 1)
            cellmag = np.sqrt((d["VE"][:, k].reshape(g * g, BINS) ** 2).sum(1)).reshape(g, g)
            fig.add_trace(go.Heatmap(z=cellmag, zmin=0, showscale=False, hoverinfo="skip",
                                     colorscale=[[0, "#FFFFFF"], [1, "#00462A"]]), 2, k + 1)
        fig.update_xaxes(visible=False)
        fig.update_yaxes(visible=False, autorange="reversed", scaleanchor="x")
        for i in range(2, 7):
            fig.layout[f"yaxis{i}"].scaleanchor = f"x{i}"
        fig.update_annotations(font=dict(color=G900, size=14))
        for txt, yy in [("픽셀 PCA", 0.78), ("에지 PCA", 0.22)]:
            fig.add_annotation(text=f"<b>{txt}</b>", x=-0.03, y=yy, xref="paper", yref="paper", textangle=-90,
                               showarrow=False, font=dict(color=G900, size=14))
        chart(base_layout(fig, 480, legend=False).update_layout(margin=dict(l=40, r=10, t=40, b=10)))
        expl("위(픽셀 PC): 어느 위치의 밝기가 함께 변하는지. 파랑/주황은 서로 반대 방향.",
             "아래(에지 PC): 8x8 칸 중 윤곽 변화에 크게 반응하는 칸. 진한 초록일수록 크게 반응 (0 = 흰색).",
             "제목의 %는 그 PC가 설명하는 분산 비율.")
    with panel("점수 지도 (★ = 선택한 사진)"):
        zp = (x - d["mu"]) @ d["V"][:, :2]
        ze = (hog_features(x) - d["mu_h"]) @ d["VE"][:, :2]
        cat = d["meta"]["category"]
        fig = make_subplots(rows=1, cols=2, subplot_titles=("픽셀 PCA", "에지 PCA"), horizontal_spacing=0.08)
        for col, (sc, star) in enumerate([(d["S"], zp), (d["Z"], ze)], start=1):
            for c, colr in CAT_COL.items():
                msk = (cat == c).to_numpy()
                fig.add_trace(go.Scattergl(x=sc[msk, 0], y=sc[msk, 1], mode="markers", name=c, legendgroup=c,
                                           showlegend=col == 1, marker=dict(color=colr, size=5, opacity=0.4),
                                           hovertemplate=c + "<extra></extra>"), 1, col)
            fig.add_trace(go.Scatter(x=[star[0]], y=[star[1]], mode="markers", name=f"★ {name}", showlegend=col == 1,
                                     marker=dict(symbol="star", size=20, color="#111", line=dict(color="#fff", width=1.5))), 1, col)
            fig.update_xaxes(title_text="PC1 점수", row=1, col=col)
            fig.update_yaxes(title_text="PC2 점수", row=1, col=col)
        fig.update_annotations(font=dict(color=G900, size=14))
        base_layout(fig, 400).update_layout(legend=dict(orientation="v", x=0.44, y=0.98, xanchor="right", yanchor="top",
                                                        bgcolor="rgba(255,255,255,0.85)", bordercolor="#333", borderwidth=1))
        chart(fig)
        expl("카탈로그 2,000장을 PC1, PC2 점수로 찍은 지도. 색 = 카테고리, ★ = 선택한 사진.",
             "같은 카테고리가 모여 있을수록 그 PC가 카테고리를 구분하는 데 쓸모가 있음.",
             "두 지도의 축 숫자 크기가 다른 것은 단위가 달라서임 (픽셀 밝기 단위 vs 정규화된 에지 특징 단위).")
    with panel("PC별 분류력: 분산이 큰 PC가 카테고리를 잘 가르는가?"):
        n = 20
        fig = make_subplots(rows=2, cols=2, vertical_spacing=0.2, horizontal_spacing=0.08,
                            subplot_titles=("픽셀 PCA: 분산 설명", "에지 PCA: 분산 설명",
                                            "픽셀 PCA: 카테고리 구분력", "에지 PCA: 카테고리 구분력"))
        pcs = [f"{i}" for i in range(1, n + 1)]
        vmax = 100 * max(d["ve"][:n].max(), d["ve_e"][:n].max()) * 1.1
        smax = 100 * max(d["sep_pix"].max(), d["sep_edge"].max()) * 1.1
        for c, (ve, sep) in enumerate([(d["ve"], d["sep_pix"]), (d["ve_e"], d["sep_edge"])], start=1):
            fig.add_trace(go.Bar(x=pcs, y=100 * ve[:n], marker_color="#C9D6CE",
                                 hovertemplate="PC%{x}: %{y:.1f}%<extra></extra>"), 1, c)
            fig.add_trace(go.Bar(x=pcs, y=100 * sep, marker_color="#177F57",
                                 hovertemplate="PC%{x}: %{y:.1f}%<extra></extra>"), 2, c)
            fig.update_yaxes(range=[0, vmax], title_text="설명 분산 비율 (%)" if c == 1 else None, row=1, col=c)
            fig.update_yaxes(range=[0, smax], title_text="카테고리 구분력 (%)" if c == 1 else None, row=2, col=c)
            fig.update_xaxes(title_text="PC 번호", row=2, col=c)
        fig.update_annotations(font=dict(color=G900, size=14))
        chart(base_layout(fig, 440, legend=False).update_layout(margin=dict(l=10, r=10, t=40, b=10)))
        expl("위 두 개: PC가 설명하는 분산 비율 (%). 아래 두 개: 그 PC 점수의 변동 중 카테고리 차이로 설명되는 비율 (%).",
             "카테고리 구분력은 통계학의 에타 제곱으로 정해졌습니다.",
             "에지 PCA는 PC1이 분산은 픽셀보다 작지만 카테고리 구분력은 가장 큼.")


# ---------------------------------------------------------------- ③ 성능 평가
def section_perf(d):
    why("성능 평가: 어느 PCA가 카테고리를 더 잘 맞힐까?",
        "평가 방법: 2,000장을 5묶음으로 나눠, 훈련 1,600장으로만 PCA를 만들고 시험 400장은 그 PCA에 투영만 해서 "
        "가장 가까운 5장의 다수결(kNN)로 카테고리를 맞힘. 2번 반복. (시험 사진이 PCA 계산에 들어가지 않음)")
    rp, re = d["rule"]["픽셀 PCA"], d["rule"]["에지 PCA"]
    left, right = st.columns([7, 5], gap="medium")
    with left, panel("K(PC 수)별 정확도 (평균 ± 표준오차)"):
        fig = go.Figure()
        for m, col, r in [("픽셀 PCA", PIX, rp), ("에지 PCA", EDGE, re)]:
            c = d["curve"][d["curve"]["method"] == m]
            fig.add_trace(go.Scatter(x=c["K"], y=100 * c["mean"], mode="lines+markers", name=m, line=dict(color=col),
                                     error_y=dict(type="data", array=100 * c["se"], color=col, thickness=1.2, width=3),
                                     hovertemplate="K=%{x}: %{y:.1f}%<extra>" + m + "</extra>"))
            fig.add_vline(x=r["K"], line_dash="dot", line_color=col)
        fig.update_xaxes(type="log", title_text="사용한 PC 수 K (로그 눈금) · 점선: 선택된 K",
                         tickvals=[1, 2, 5, 10, 20, 50, 100, 300])
        fig.update_yaxes(title_text="정확도 (kNN, 교차검증, %)", range=[0, 100])
        chart(base_layout(fig, 340))
        expl("가로축은 로그 눈금: 작은 K 구간(1~30)이 급하게 오르는 모습을 보기 위함.",
             "K가 작을 때는 정보 부족으로 낮다가, 어느 K 이후로는 거의 늘지 않고 평평해짐.",
             "에지 PCA가 모든 K 구간에서 픽셀 PCA보다 높음.")
    with right, panel("K 선택 규칙"):
        for nm, r, k90 in [("픽셀 PCA", rp, d["k90"]["pixel_k90"]), ("에지 PCA", re, d["k90"]["edge_k90"])]:
            html(f"<h5 style='margin:6px 0 4px;font-size:15px;font-weight:700;color:var(--ink);padding:0'>{nm}</h5>"
                 f"<p style='margin:0 0 4px;color:var(--ink2)'>최고 정확도 {100 * r['best']:.1f}% (K={r['best_K']}, 표준오차 {100 * r['best_se']:.1f}%p).</p>"
                 f"<p style='margin:0 0 4px;color:var(--ink2)'>규칙: 최고 − 표준오차 이상인 가장 작은 K = {r['K']} (정확도 {100 * r['acc']:.1f}%).</p>"
                 f"<p style='margin:0 0 8px;color:var(--ink2)'>참고: 설명 분산 90%에 필요한 K = {k_txt(k90)}.</p>")
        help_block("표준오차는 반복된 시험 묶음(10개)의 정확도로 구한 근사값입니다.")
        expl("정확도 = 시험 사진 중 예측 카테고리가 실제와 같은 사진 수 ÷ 시험 사진 수. (예측 = 가장 가까운 5장의 다수결)",
             "예: 시험 400장 중 336장을 맞히면 336 ÷ 400 = 84%.",
             "시험 묶음 10개(5묶음 × 2회) 각각의 정확도를 구해 평균낸 값입니다. 표준오차(10개 값의 표준편차 ÷ √10)는 묶음이 바뀔 때 이 평균이 흔들리는 정도.",
             "최고 정확도에서 표준오차를 뺀 값(기준선) 이상인 K 중 가장 작은 K를 고릅니다. 예) 에지는 84.2% − 0.5%p = 83.7%이고, 이 이상인 가장 작은 K가 50(84.1%)입니다.")
    left, right = st.columns(2, gap="medium")
    with left, panel("혼동행렬 (2회 반복 중 첫 번째 반복의 예측만 모았습니다.)"):
        with st.container(key="pill_cm"):
            m = st.radio("PCA", ["픽셀 PCA", "에지 PCA"], index=1, horizontal=True, key="cm_m")
        r = d["rule"][m]
        K = st.selectbox("K", d["G"], index=d["G"].index(r["K"]), key=f"cm_k_{m}")
        lv = d["lv"]
        pred = np.array(lv)[d["preds"][m][:, d["G"].index(K)] - 1]
        cm = pd.crosstab(pd.Categorical(d["meta"]["category"], lv), pd.Categorical(pred, lv), dropna=False).to_numpy()
        pp = cm / cm.sum(1, keepdims=True)
        fig = go.Figure(go.Heatmap(z=pp, x=lv, y=lv, zmin=0, zmax=1, showscale=False, text=cm,
                                   texttemplate="%{text}", textfont=dict(size=15),
                                   colorscale=[[0, "#FFFFFF"], [1, "#177F57"]],
                                   hovertemplate="실제 %{y} → 예측 %{x}: %{text}장<extra></extra>"))
        fig.update_yaxes(autorange="reversed", title_text="실제 카테고리", showgrid=False)
        fig.update_xaxes(title_text="예측 카테고리", showgrid=False)
        fig.update_layout(title=dict(text=f"{m}, K={K}, 정확도 {100 * np.trace(cm) / cm.sum():.1f}%", font=dict(size=14, color=G900)))
        chart(base_layout(fig, 320, legend=False).update_layout(margin=dict(l=10, r=10, t=40, b=10)))
        expl("행 = 실제 카테고리, 열 = 예측 카테고리. 대각선(진한 칸)이 맞힌 개수.",
             "대각선 밖의 숫자가 어떤 카테고리끼리 헷갈리는지 보여줌 (색은 행 기준 비율).",
             "정확도 = 대각선 합 ÷ 2,000. 2번 반복 중 첫 번째 반복만 모은 표라서, 위 그래프(10개 평균)와 0.1%p 정도 다를 수 있음.")
    with right, panel("속도·메모리"):
        if st.button("벤치마크 실행", key="bench_btn"):
            st.session_state["bench"] = benchmark(d)
        if "bench" in st.session_state:
            table(st.session_state["bench"])
        expl("검색 시간: 사진 1장에 대해 가장 가까운 5장을 찾는 평균 시간 (ms).",
             "PCA 없이 4,096차원 그대로 비교하면 느리고 메모리가 큼.(카탈로그 1번 사진 한 장을 기준으로 2,000장 전체와 각각 거리를 재고 거리가 가장 작은 5장을 뽑습니다.)",
             "에지 PCA 시간에는 에지 특징 계산이 포함됨. 두 PCA의 K는 각자 선택된 값이라 서로 다름.")
    with panel("결론: 픽셀 PCA vs 에지 PCA"):
        html("<ul class='expl' style='margin-top:0'>"
             f"<li><b>분산(정보량)은 픽셀이 더 잘 담는다. </b>K=100에서 누적 설명 분산 픽셀 {100 * d['cumve'][99]:.1f}% > 에지 {100 * d['cumve_e'][99]:.1f}% (K 선택 탭).</li>"
             f"<li><b>분류는 에지가 더 잘한다. </b>최고 정확도 에지 {100 * re['best']:.1f}% > 픽셀 {100 * rp['best']:.1f}%, 차이 약 {100 * (re['best'] - rp['best']):.1f}%p는 표준오차의 약 20배. "
             f"에지 PC1은 분산이 작아도 카테고리 구분력이 약 {100 * d['sep_edge'][0]:.0f}%로 가장 큼 (PC 해석 탭).</li>"
             f"<li><b>그래서 K는 분산이 아니라 정확도로 정한다. </b>분산 90%에 필요한 K는 픽셀 {k_txt(d['k90']['pixel_k90'])}, 에지 {k_txt(d['k90']['edge_k90'])}인데 "
             f"정확도 기준 K는 {rp['K']}, {re['K']}이고, 압축하면 검색이 크게 빨라짐.</li>"
             "<li><b>틀리는 곳은 비슷하다. </b>Boots는 잘 맞히고 Sandals, Shoes, Slippers끼리 헷갈림.</li></ul>"
             "<p style='color:var(--amber-d);margin:8px 0 4px'><b>한계: </b>이 데이터 2,000장·카테고리 4개 안에서의 결과이고, 표준오차는 근사값.</p>"
             "<p style='color:var(--ink2);margin:0'><b>보완 방안: </b>다른 신발 사진·더 많은 카테고리로 같은 평가를 반복해 일반화 확인</p>")


def benchmark(d, reps=20):
    x = d["X"][0].astype(float)
    Xd = d["X"].astype(float)
    kp, ke = d["rule"]["픽셀 PCA"]["K"], d["rule"]["에지 PCA"]["K"]
    Sp, Vp, Ze, Ve = d["S"][:, :kp].copy(), d["V"][:, :kp].copy(), d["Z"][:, :ke].copy(), d["VE"][:, :ke].copy()

    def tm(f):
        t = time.perf_counter()
        for _ in range(reps):
            f()
        return (time.perf_counter() - t) / reps * 1000

    t_full = tm(lambda: np.argsort(((Xd - x) ** 2).sum(1))[:5])
    t_pix = tm(lambda: np.argsort(((Sp - (x - d["mu"]) @ Vp) ** 2).sum(1))[:5])
    t_edge = tm(lambda: np.argsort(((Ze - (hog_features(x) - d["mu_h"]) @ Ve) ** 2).sum(1))[:5])
    mb = lambda *a: round(sum(v.nbytes for v in a) / 1e6, 1)
    return pd.DataFrame({
        "방식": ["픽셀 4,096차원 (PCA 없음)", f"픽셀 PCA (K={kp})", f"에지 PCA (K={ke}, 특징 계산 포함)"],
        "검색 시간(ms)": [round(t_full, 2), round(t_pix, 2), round(t_edge, 2)],
        "메모리(MB)": [mb(Xd), mb(Sp, Vp, d["mu"]), mb(Ze, Ve, d["mu_h"])]})



# ---------------------------------------------------------------- 화면
def render():
    d = load()
    rp, re = d["rule"]["픽셀 PCA"], d["rule"]["에지 PCA"]
    hero("신발 이미지 PCA", "같은 PCA인데, 입력만 다르면 무엇이 달라질까?",
         "신발 사진을 픽셀 밝기와 윤곽 방향, 두 가지 입력으로 PCA에 넣고 K 선택, PC 해석, 성능 평가 순서로 비교합니다.",
         [("1", "K 선택", "PC를 몇 개 쓰면 충분할까?"), ("2", "PC 해석", "PC 축은 무엇을 담을까?"),
          ("3", "성능 평가", "어느 PCA가 더 잘 맞힐까?")], tab="pca")
    kpi_strip([dict(label="카탈로그 사진", value=f"{len(d['X']):,}", unit="장", sub=f"{d['meta']['category'].nunique()}개 카테고리 · 64×64 흑백"),
               dict(label="픽셀 PCA 최고 정확도", value=f"{100 * rp['best']:.1f}", unit="%", sub=f"입력 4,096차원 · K={rp['best_K']}"),
               dict(label="에지 PCA 최고 정확도", value=f"{100 * re['best']:.1f}", unit="%", sub=f"입력 768차원 · K={re['best_K']}"),
               dict(label="분산 90%에 필요한 K", text=f"픽셀 {k_txt(d['k90']['pixel_k90'])} · 에지 {k_txt(d['k90']['edge_k90'])}",
                    sub="누적 설명 분산 기준")])
    left, right = shell(side=True)
    with right:
        i = steps(["K 선택", "PC 해석", "성능 평가"], key="step_pca")
    with left, control_panel():
        if i == 0:
            cp_group("입력 사진과 K")
            x, name, _ = photo_input(d, "k")
            K = st.slider("K (사용할 PC 수)", 1, 300, 100, key="k_K")
            help_block("파랑 = 픽셀 PCA, 주황 = 에지 PCA. 가로 점선: 누적 설명 분산 80 / 90 / 95%")
        elif i == 1:
            cp_group("점수 지도에 쓸 사진")
            x, name, _ = photo_input(d, "m")
            help_block("점수 지도의 ★ 위치에 쓰이는 사진입니다.")
        else:
            cp_group(hint="이 탭은 카탈로그 2,000장 전체를 교차검증한 결과를 보여 줍니다. 혼동행렬의 PCA·K 선택과 벤치마크 실행은 본문에서 조절합니다.")
    with right:
        if i == 0:
            section_k(d, x, K)
        elif i == 1:
            section_m(d, x, name)
        else:
            section_perf(d)
