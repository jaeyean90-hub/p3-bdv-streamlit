# 빅데시 · P3 Streamlit 앱

실행
```bash
pip install -r requirements.txt
streamlit run app.py
```

구성
- `app.py`: 탭 5개 (PCA, Data 1, Data 2, AI, 내 조건으로 보기)
- `tabs/`: 탭별 코드, `style.py`는 공통 디자인
- `data/`: 앱이 읽는 결과표. `data/data1/sales_weather.csv`는 Data 1 원자료((병합)매출+기온.csv)로, 슬라이더를 움직이면 앱에서 다시 계산합니다.
  `data/data1/korea_provinces.json`: 시도 경계 (southkorea-maps, KOSTAT 2013 단순화본)
- `tools/`: 팀 R 결과물(rds)·CSV에서 `data/`를 만드는 스크립트
  - `export_data1.py`: Data 1 분석 재현 → `data/data1/`
  - `export_data2.py`: `data2_cache.rds` → `data/data2/`
  - `export_pca.py`: PCA 탭 `data/*.rds` → `data/pca/`
