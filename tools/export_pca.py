"""PCA 탭(신발 이미지) 사전 계산 결과(data/*.rds)를 Streamlit용 npz/csv로 옮긴다.
실행: python tools/export_pca.py <rds가 있는 data 폴더> data/pca
(분석 자체는 팀원의 precompute.R 결과를 그대로 사용, 여기서는 형식만 바꿈)"""
import json, sys
from pathlib import Path
import numpy as np
import rdata

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
P = rdata.read_rds(src / "pca.rds"); E = rdata.read_rds(src / "edge.rds")
X = rdata.read_rds(src / "images.rds"); perf = rdata.read_rds(src / "perf.rds")

np.savez_compressed(out / "pixel.npz", mu=P["mu"].astype(np.float32), V=P["V"].astype(np.float32),
                    S=P["S"].astype(np.float32), ve=P["ve"], cumve=P["cumve"])
np.savez_compressed(out / "edge.npz", mu=E["mu_h"].astype(np.float32), V=E["V"].astype(np.float32),
                    Z=E["Z"].astype(np.float32), ve=E["ve"], cumve=E["cumve"])
np.savez_compressed(out / "images.npz", X=np.clip(X, 0, 255).astype(np.uint8))
P["meta"].to_csv(out / "meta.csv", index=False)
perf["curve"].to_csv(out / "curve.csv", index=False)
G = [int(g) for g in perf["G"]]
preds = {k: np.asarray(v).astype(np.int16) for k, v in perf["preds"].items()}
np.savez_compressed(out / "preds.npz", G=np.array(G), lv=np.array([str(s) for s in perf["lv"]]), **preds)

def k_or_none(a):
    v = float(np.asarray(a).ravel()[0])
    return None if np.isnan(v) else int(v)
json.dump({"pixel_k90": k_or_none(P["k90"]), "edge_k90": k_or_none(E["k90"])},
          open(out / "summary.json", "w"))
print("done", G, list(preds), {k: v.shape for k, v in preds.items()})
