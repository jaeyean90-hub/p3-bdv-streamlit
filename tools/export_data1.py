"""Data 1 (생수 소비 × 기상) 분석을 팀 Shiny 앱과 같은 방식·기본값으로 계산해 집계표만 CSV로 저장.

Shiny 기본값과 동일: 저소비 = 지역별 소비지수 하위 30%, 한랭기 = 평균기온 13°C 미만, 기온 시나리오 +2°C.
사용법:  python tools/export_data1.py "<(병합)매출+기온.csv 경로>"
"""
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm

CUT, COLD, DELTA = 0.30, 13, 2.0
src = Path(sys.argv[1] if len(sys.argv) > 1 else "(병합)매출+기온.csv")
out = Path(__file__).resolve().parents[1] / "data" / "data1"
out.mkdir(parents=True, exist_ok=True)

raw = pd.read_csv(src, encoding="utf-8-sig")
df = raw.dropna(subset=["생수매출", "생수비중"]).query("생수매출 > 0").copy()
df["연도"], df["월"] = df["ym"] // 100, df["ym"] % 100
g = df.groupby("시도")
df["상대소비지수"] = df["생수매출"] / g["생수매출"].transform("mean") * 100
df["상대매장지수"] = df["매장수"] / g["매장수"].transform("mean")
df["저소비"] = (df["상대소비지수"] <= g["상대소비지수"].transform(lambda s: s.quantile(CUT))).astype(int)

W = ["평균기온", "폭염일수", "평균습도"]
m = df.dropna(subset=W + ["상대매장지수"]).query("상대매장지수 > 0").copy()
m["log_store"] = np.log(m["상대매장지수"])

# Step 1: 기상 변수 표준화 로지스틱 회귀 (상대매장지수 통제)
Z = m[W].apply(lambda s: (s - s.mean()) / s.std())
fit_z = sm.GLM(m["저소비"], sm.add_constant(pd.concat([Z, m["log_store"]], axis=1)), family=sm.families.Binomial()).fit()
coef = pd.DataFrame({"변수": W, "효과크기": fit_z.params[W].values,
                     "lo": fit_z.conf_int().loc[W, 0].values, "hi": fit_z.conf_int().loc[W, 1].values})
coef.to_csv(out / "step1_coef.csv", index=False)

# Step 2: 월별 저소비 비율, 지역별 연속 저소비 지속률
monthly = df.groupby("월")["저소비"].mean().mul(100).rename("저소비발생률").reset_index()
monthly.to_csv(out / "step2_monthly.csv", index=False)
st = df.assign(t=df["연도"] * 12 + df["월"]).groupby(["시도", "t"])["저소비"].mean().ge(0.5).rename("low").reset_index()
nxt = st.rename(columns={"t": "t_prev", "low": "next_low"}).assign(t=lambda x: x["t_prev"] - 1)[["시도", "t", "next_low"]]
pj = st.merge(nxt, on=["시도", "t"], how="left")
pj = pj[pj["low"] & pj["next_low"].notna()]
pers = pj.groupby("시도").agg(분모=("low", "size"), 분자=("next_low", lambda s: int(s.astype(bool).sum()))).reset_index()
pers["지속률"] = pers["분자"] / pers["분모"] * 100
pers.to_csv(out / "step2_persistence.csv", index=False)

# Step 3: 원척도 로지스틱 모형으로 기온 +Δ°C 시나리오, 우선순위 점수
X = sm.add_constant(m[W + ["log_store"]])
fit = sm.GLM(m["저소비"], X, family=sm.families.Binomial()).fit()
Xf = X.copy(); Xf["평균기온"] += DELTA
m["p0"], m["p1"], m["cold"] = fit.predict(X), fit.predict(Xf), m["평균기온"] < COLD
def summ(q):
    c = q[q["cold"]] if q["cold"].any() else q
    return pd.Series({"한랭기관측수": int(q["cold"].sum()),
                      "한랭기저소비빈도": q.loc[q["cold"], "저소비"].mean() * 100 if q["cold"].any() else 0,
                      "기준위험": c["p0"].mean() * 100, "시나리오위험": c["p1"].mean() * 100})
reg = m.groupby("시도").apply(summ).reset_index()
reg["위험변화"] = reg["시나리오위험"] - reg["기준위험"]
reg = reg.merge(pers, on="시도", how="left").fillna({"지속률": 0, "분모": 0, "분자": 0})
s01 = lambda x: (x - x.min()) / (x.max() - x.min()) if x.max() > x.min() else x * 0 + 0.5
reg["위험점수"] = ((0.5 * s01(reg["지속률"]) + 0.5 * s01(reg["한랭기저소비빈도"])) * 100).round(1)
reg = reg.sort_values(["위험점수", "지속률"], ascending=False).reset_index(drop=True)
reg["순위"] = np.arange(1, len(reg) + 1)
reg.to_csv(out / "step3_priority.csv", index=False)

# 체험 탭용: 지역 × 월 평균기온 (여러 해 평균)
df.groupby(["시도", "월"])["평균기온"].mean().round(1).reset_index().to_csv(out / "region_month_temp.csv", index=False)

summary = {"n_raw": len(raw), "n_used": len(df), "n_region": int(df["시도"].nunique()), "n_low": int(df["저소비"].sum()),
           "cut": CUT, "cold": COLD, "delta": DELTA,
           "cold_rate": df.loc[df["평균기온"] < COLD, "저소비"].mean() * 100,
           "warm_rate": df.loc[df["평균기온"] >= COLD, "저소비"].mean() * 100,
           "temp_low": df.loc[df["저소비"] == 1, "평균기온"].mean(), "temp_normal": df.loc[df["저소비"] == 0, "평균기온"].mean(),
           "period": f"{df['ym'].min()}–{df['ym'].max()}"}
(out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))
print(json.dumps(summary, ensure_ascii=False)); print(coef); print(monthly.round(1).T); print(pers.sort_values("지속률", ascending=False).head(3)); print(reg[["시도", "위험점수", "한랭기저소비빈도", "지속률", "위험변화"]].round(2).to_string())
