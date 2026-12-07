"""내 조건으로 보기 (for fun).

두 분석의 결과를 '나란히' 보여줄 뿐, 두 데이터를 합쳐 만든 예측 모델이 아니다.
- 나이·성별 → Data 2 (KNHANES 집계: 연령대·성별 AI 미달 비율)
- 날짜·지역 → Data 1 (생수 소비 분석 결과)
- 권장량 → 2020 한국인 영양소 섭취기준 (우리 분석이 아니라 공식 기준)
"""
import datetime as dt
from pathlib import Path

import pandas as pd
import streamlit as st

from tabs.style import AMBER, GREEN, GREEN_DARK, hero, html, insight, panel, placeholder

ROOT = Path(__file__).resolve().parents[1] / "data"
SIDO = ["서울특별시", "부산광역시", "대구광역시", "인천광역시", "광주광역시", "대전광역시", "울산광역시",
        "세종특별자치시", "경기도", "강원도", "충청북도", "충청남도", "전라북도", "전라남도", "경상북도",
        "경상남도", "제주특별자치도"]
SHORT = {"서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천",
         "광주광역시": "광주", "대전광역시": "대전", "울산광역시": "울산", "세종특별자치시": "세종",
         "경기도": "경기", "강원도": "강원", "충청북도": "충북", "충청남도": "충남", "전라북도": "전북",
         "전라남도": "전남", "경상북도": "경북", "경상남도": "경남", "제주특별자치도": "제주"}

# 단계 표시: (라벨, 글자색, 배경색)
# 음식 1회분 수분(mL): 국민건강영양조사 2024, 65세 이상이 실제로 먹은 1회분의 중앙값
# (재료별 NF_WATER 합. 국물·밥 짓는 물 같은 조리수는 KNHANES에 기록되지 않음 → 앱의 총수분과 같은 기준)
FOOD_WATER = [("🍚", "밥", "공기", 10), ("🍲", "국·찌개·탕", "그릇", 47), ("🍜", "국물 있는 면", "그릇", 64),
              ("🥣", "죽", "그릇", 43), ("🍎", "과일", "회", 109), ("🥛", "우유·두유·요구르트", "잔", 167)]

LEVEL = {"높음": ("🔴 위험도: 높음", "#B42318", "#FEE4E2"),
         "보통": ("🟠 위험도: 보통", "#B54708", "#FEF0C7"),
         "낮음": ("🟢 위험도: 낮음", "#1B4332", "#D8F3DC")}


def age_band(age):
    return "65–69" if age < 70 else "70–74" if age < 75 else "75–79" if age < 80 else "80+"


def age_level(band):
    # Data 2: AI 미달 비율이 65–69세 약 50% → 70대 약 60% → 80세 이상 약 80%
    return "낮음" if band == "65–69" else "높음" if band == "80+" else "보통"


POINT = {"낮음": 0, "보통": 1, "높음": 2}


def read_optional(name):
    p = ROOT / "data1" / name
    return pd.read_csv(p) if p.exists() else None


def badge(level):
    label, fg, bg = LEVEL[level]
    return (f'<span style="background:{bg};color:{fg};font-weight:700;font-size:14px;'
            f'padding:3px 10px;border-radius:999px;margin-left:6px;white-space:nowrap;display:inline-block">{label}</span>')


def strip(labels, values, selected, tiers):
    """칸마다 값에 따라 색을 칠하고, 선택한 칸에 테두리를 두른 한 줄 막대."""
    colors = {"높음": "#F97066", "보통": "#FDB022", "낮음": "#95D5B2"}
    cells = []
    for lab, val, tier in zip(labels, values, tiers):
        on = lab == selected
        cells.append(
            f'<div style="flex:1;text-align:center">'
            f'<div style="height:30px;border-radius:6px;background:{colors[tier]};'
            f'{"outline:3px solid " + GREEN_DARK + ";outline-offset:1px;" if on else "opacity:.75;"}"></div>'
            f'<div style="font-size:11px;margin-top:3px;color:{GREEN_DARK if on else "#5B6B63"};'
            f'font-weight:{800 if on else 400}">{lab}</div></div>')
    return f'<div style="display:flex;gap:3px;margin:8px 0 6px">{"".join(cells)}</div>'


def render():
    hero("최종 목표 · 물을 적게 마시는 노인은 누구일까?",
         "내 조건으로 보는 노인 수분 섭취",
         "날짜·지역·나이·성별을 고르면, 그런 노인에 대해 Data 1과 Data 2가 무엇을 말했는지 한눈에 보여드립니다.")

    html("<div style='height:36px'></div>")
    with panel():
        html("<h4 class='panel-title'>🧓 가상의 노인이 되어 보세요!</h4>"
             "<p class='help-block' style='margin:0 0 8px'>날짜, 사는 곳, 나이, 성별을 입력하면 아래 결과가 바로 바뀌어요.</p>")
        c1, c2, c3, c4 = st.columns(4)
        day = c1.date_input("날짜", dt.date(2026, 11, 23))
        sido = c2.selectbox("사는 곳 (시도)", SIDO, index=SIDO.index("경기도"))
        age = c3.number_input("나이 (65세 이상)", min_value=65, max_value=100, value=72, step=1)
        with c4, st.container(key="pill_sex"):
            sex = st.radio("성별", ["남성", "여성"], horizontal=True)

    # ── 세 결과 계산 ──
    ai = 2100 if sex == "남성" else 1800
    band = age_band(age)
    a_lv = age_level(band)
    age5 = pd.read_csv(ROOT / "data2" / "eda_age5.csv")
    peer = age5[(age5["sex_lab"] == sex) & (age5["age_band"] == band)].iloc[0]

    temp = read_optional("region_month_temp.csv")
    month_tbl, region_tbl = read_optional("step2_monthly.csv"), read_optional("step3_priority.csv")

    m = month_tbl.sort_values("월").reset_index(drop=True)
    m["순위"] = m["저소비발생률"].rank(ascending=False, method="min").astype(int)
    m["단계"] = m["순위"].map(lambda r: "높음" if r <= 4 else "보통" if r <= 8 else "낮음")
    mrow = m[m["월"] == day.month].iloc[0]
    m_lv = mrow["단계"]

    g = region_tbl.sort_values("순위").reset_index(drop=True)
    g["단계"] = g["순위"].map(lambda r: "높음" if r <= 5 else "보통" if r <= 11 else "낮음")
    has_region = sido in set(g["시도"])
    r_lv = g.loc[g["시도"] == sido, "단계"].iloc[0] if has_region else None

    # ── 종합 위험도: 나이 2배 + 시기 + 지역 ──
    score = 2 * POINT[a_lv] + POINT[m_lv] + (POINT[r_lv] if has_region else 0)
    top = 8 if has_region else 6
    total = "낮음" if score <= top * 0.3 else "높음" if score >= top * 0.75 else "보통"
    _, fg, bg = LEVEL[total]

    html(f"<div class='d2-why' style='margin:34px 0 20px'><h3>{day.month}월 {day.day}일, {sido}에 사는 {age}세 {sex}이라면?</h3>"
         "<p>Data 1과 Data 2의 결과를 이 조건에 맞춰 모아 봤어요.</p></div>")
    st.space(12)
    parts = [f"나이 {age}세 {badge(a_lv)}", f"시기 {day.month}월 {badge(m_lv)}"]
    parts.append(f"지역 {SHORT[sido]} {badge(r_lv)}" if has_region else f"지역 {SHORT[sido]} (자료 없음)")
    st.markdown(
        f'<div style="background:{bg};border-radius:18px;padding:18px 24px;margin:0 0 18px">'
        f'<div style="font-size:14px;font-weight:700;color:{fg}">노인 중 음수량 부족 위험도</div>'
        f'<div style="font-size:30px;font-weight:800;color:{fg};margin:2px 0 8px">{LEVEL[total][0]}</div>'
        f'<div style="font-size:14.5px;color:#1B4332;display:flex;flex-wrap:wrap;gap:6px 18px">'
        f'{"".join(f"<span>{x}</span>" for x in parts)}</div>'
        f'<div style="font-size:12.5px;color:#5B6B63;margin-top:8px">세 단계를 점수로 더한 값이에요 '
        f'(낮음 0 · 보통 1 · 높음 2점, Data 2에서 가장 뚜렷했던 나이는 2배).</div></div>',
        unsafe_allow_html=True)

    st.space(12)
    a, b = st.columns(2, gap='medium')
    with a:
        cups = ai / 200
        st.markdown(f'<div class="card"><div class="qnum">오늘의 권장 수분</div><h3>하루 총수분 {ai:,} mL</h3>'
                    f'<div style="font-size:26px;letter-spacing:2px">{"💧" * int(cups)}</div>'
                    f'<div class="how">200 mL 컵으로 치면 약 {cups:.1f}잔 분량이에요. 이 중 일부는 국·밥·과일 같은 '
                    f'음식에서 채워져요(아래 계산기에서 확인). (2020 한국인 영양소 섭취기준, 65세 이상 {sex})</div></div>',
                    unsafe_allow_html=True)
    with b:
        n10 = round(peer["low_rate"] * 10)
        dots = (f'<span style="color:{AMBER}">{"●" * n10}</span>'
                f'<span style="color:{GREEN}">{"●" * (10 - n10)}</span>')
        st.markdown(f'<div class="card"><div class="qnum">나와 비슷한 노인은? · Data 2</div>'
                    f'<h3>{band}세 {sex} 10명 중 {n10}명이 기준 미달 {badge(a_lv)}</h3>'
                    f'<div style="font-size:30px;letter-spacing:6px;line-height:1.1">{dots}</div>'
                    f'<div style="font-size:12.5px;color:#5B6B63;margin:2px 0 6px">'
                    f'<span style="color:{AMBER}">●</span> 권장량 미달 &nbsp; '
                    f'<span style="color:{GREEN}">●</span> 권장량 충족</div>'
                    f'<div class="how">AI 미달 비율 {100 * peer["low_rate"]:.1f}% · 평균 총수분 {peer["mean_total"]:,.0f} mL '
                    f'(국민건강영양조사 2022–2024, n={int(peer["n"]):,})</div></div>', unsafe_allow_html=True)

    st.space(18)
    c, e = st.columns(2, gap='medium')
    with c:
        rate, rank = float(mrow["저소비발생률"]), int(mrow["순위"])
        n10 = round(rate / 10)
        t = temp[(temp["시도"] == sido) & (temp["월"] == day.month)] if temp is not None else pd.DataFrame()
        temp_txt = f"{sido} {day.month}월 평균기온은 {float(t['평균기온'].iloc[0]):.1f}°C예요. " if not t.empty else ""
        st.markdown(
            f'<div class="card"><div class="qnum">이맘때는? · Data 1</div>'
            f'<h3>{day.month}월은 1년 중 {rank}번째로 물을 덜 사는 달 {badge(m_lv)}</h3>'
            f'{strip([f"{i}월" for i in m["월"]], m["저소비발생률"], f"{day.month}월", m["단계"])}'
            f'<div class="how">지난 기록에서 {day.month}월은 <b>10번 중 약 {n10}번</b> 생수 소비가 평소보다 '
            f'크게 줄었어요. {temp_txt}'
            f'{"이런 달엔 갈증을 덜 느껴도 물을 일부러 챙겨 드세요!" if m_lv == "높음" else ""}</div></div>',
            unsafe_allow_html=True)
    with e:
        if has_region:
            r = g[g["시도"] == sido].iloc[0]
            st.markdown(
                f'<div class="card"><div class="qnum">우리 지역은? · Data 1</div>'
                f'<h3>{len(g)}개 지역 중 {int(r["순위"])}위 {badge(r_lv)}</h3>'
                f'{strip([SHORT[s] for s in g["시도"]], g["위험점수"], SHORT[sido], g["단계"])}'
                f'<div class="how">왼쪽일수록 추운 달에 생수 소비가 잘 줄고, 한번 줄면 오래가는 지역이에요. '
                f'{SHORT[sido]} 지역은 추운 달의 <b>{r["한랭기저소비빈도"]:.0f}%</b>에서 소비가 줄었고, '
                f'그중 <b>{r["지속률"]:.0f}%</b>는 다음 달까지 이어졌어요.</div></div>', unsafe_allow_html=True)
        else:
            placeholder(f"📍 <b>우리 지역은? · Data 1</b><br>{sido}는 Data 1 매출 자료가 없어 지역 단계는 빼고 계산했어요.")

    st.space(18)
    with panel():
        html("<h4 class='panel-title'>🍽️ 오늘 먹은 음식으로 채운 수분은?</h4>"
             "<p class='help-block' style='margin:0 0 8px'>오늘 먹은 횟수를 넣으면, 음식으로 채운 수분을 빼고 "
             "물을 몇 잔 더 마시면 되는지 알려드려요.</p>")
        cols = st.columns(len(FOOD_WATER))
        food = 0
        for col, (emo, name, unit, ml) in zip(cols, FOOD_WATER):
            k = col.number_input(f"{emo} {name} ({unit})", min_value=0, max_value=10, value=0, step=1,
                                 key=f"food_{name}", help=f"1{unit}당 약 {ml} mL")
            food += k * ml
        left = max(0, ai - food)
        more = left / 200
        html(f'<div style="background:#EAF4EE;border-radius:14px;padding:14px 20px;margin:10px 0 6px">'
             f'<div style="font-size:15px;color:#1B4332">음식으로 약 <b>{food:,} mL</b>를 채웠어요. '
             f'권장량 {ai:,} mL까지 남은 수분은 <b>{left:,} mL</b>,</div>'
             f'<div style="font-size:24px;font-weight:800;color:{GREEN_DARK};margin-top:4px">'
             f'{"오늘 권장량을 채웠어요! 🎉" if left == 0 else f"물을 약 {more:.1f}잔 더 드세요 💧"}</div></div>')

    st.space(18)
    insight("종합 위험도는 개인 설문(Data 2)과 지역·월별 생수 매출(Data 1)의 단계를 단순히 더한 참고용 지표예요.")
    html("<div style='height:64px'></div>")
