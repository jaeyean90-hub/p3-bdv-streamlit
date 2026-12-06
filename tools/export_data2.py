"""Data 2 캐시(data2_cache.rds)에서 앱에 필요한 집계표만 CSV로 뽑는 스크립트.

사용법:  python tools/export_data2.py <data2_cache.rds 경로>
결과:    data/data2/*.csv  (개인 단위 데이터는 들어 있지 않음)
"""
import sys, warnings
from pathlib import Path
import pandas as pd
import rdata

warnings.filterwarnings("ignore")
src = Path(sys.argv[1] if len(sys.argv) > 1 else "data2_cache.rds")
out = Path(__file__).resolve().parents[1] / "data" / "data2"
out.mkdir(parents=True, exist_ok=True)

c = rdata.conversion.convert(rdata.parser.parse_file(src))
e, a = c["eda"], c["annual"]["2024"]

def save(df, name):
    pd.DataFrame(df).to_csv(out / f"{name}.csv", index=False, encoding="utf-8")

# EDA (3개년 통합만 사용: 필터 없음)
save(e["stats"], "eda_stats")
save(e["age5"].query("period == 'All'"), "eda_age5")
save(e["water_hist"].query("period == 'All'"), "eda_water_hist")
save(e["total_hist"].query("period == 'All'"), "eda_total_hist")
save(e["trend"], "eda_trend")
# 2024 상세 분석
for k in ["scree", "loading", "pc_groups", "cor", "pcr_path", "cv", "selected", "selection_n"]:
    save(a[k], f"y2024_{k}")
# PCA 보조 해석(식품군 heatmap)과 결론용 값
save(a["group_load"], "y2024_group_load")
save(a["group_var"], "y2024_group_var")
import json, numpy as np
dc = a["demo_coef"]
(out / "y2024_extra.json").write_text(json.dumps({
    "demo_coef": {str(k): float(v) for k, v in zip(dc.coords[list(dc.coords)[0]].values, dc.values)},
    "item_water_cor": float(np.asarray(a["item_water_cor"]).ravel()[0])}, ensure_ascii=False))
# 3개년 검증
for k in ["dims", "cv_all", "stability", "group_fit", "selection_all"]:
    save(c[k], k)
print("saved to", out)
