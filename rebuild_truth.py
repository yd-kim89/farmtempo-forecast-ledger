#!/usr/bin/env python3
"""정답 가격 독립 재구성 — 표준 라이브러리만 씁니다. 팜템포가 올린 truth/ 를 믿지 않고,
aT 도매시장 통합홈페이지 공개 「일자별 통계」 화면(https://at.agromarket.kr/domeinfo/statsDay.do, 로그인·키 없음)에서
같은 품목·날짜의 전국 단가를 직접 받아 truth/ 의 price_raw 와 대조합니다.

    python3 rebuild_truth.py                       # truth_final/(score-v2 정답) 의 모든 날짜
    python3 rebuild_truth.py --dir truth           # truth/(score-v1 정답, 과녁일 이틀 뒤 값)
    python3 rebuild_truth.py --from 2026-12-10 --to 2026-12-31

요청 사이 3초를 둡니다(공공 사이트에 부담을 주지 않도록). 품목 수 × 기간 묶음 수만큼 요청합니다.
결과 줄: PASS n / FAIL n (차이 0.5% 이내 = 같음 · 「정정 의심」은 aT 가 나중에 값을 고친 경우일 수 있음)
"""
import csv, glob, html, os, re, sys, time, urllib.parse, urllib.request
from datetime import date, timedelta

URL = "https://at.agromarket.kr/domeinfo/statsDay.do"
UA = {"User-Agent": "Mozilla/5.0 (farmtempo-forecast-ledger independent check; low-rate)"}
# 품목 → (대분류, 중분류) — aT 화면의 품목 분류 코드
CODE = {
    "감자": ("05", "01"), "고구마": ("05", "02"), "사과": ("06", "01"), "배": ("06", "02"), "토마토": ("08", "03"), "오이": ("09", "01"),
    "호박": ("09", "02"), "배추": ("10", "01"), "얼갈이배추": ("10", "02"), "양배추": ("10", "04"), "상추": ("10", "05"), "열무": ("10", "06"),
    "시금치": ("10", "08"), "미나리": ("10", "09"), "깻잎": ("10", "11"), "무": ("11", "01"), "당근": ("11", "03"), "양파": ("12", "01"),
    "대파": ("12", "02"), "풋고추": ("12", "05"), "꽈리고추": ("12", "06"), "건고추": ("12", "07"), "홍고추": ("12", "08"), "마늘": ("12", "09"),
    "피망": ("13", "02"), "파프리카": ("13", "26"),
    "딸기": ("08", "04"), "수박": ("08", "01"), "참외": ("08", "02"), "포도": ("06", "03"), "감귤": ("06", "14"), "복숭아": ("06", "04"),
    "방울토마토": ("08", "06"), "멜론": ("08", "05"), "참다래": ("06", "11"), "가지": ("09", "03"), "브로콜리": ("13", "06"), "새송이": ("17", "11"),
    "팽이": ("17", "05"), "쪽파": ("12", "03"), "생강": ("12", "10"), "알타리무": ("11", "02"), "양상추": ("13", "01"), "느타리": ("17", "01"),
    "표고": ("17", "04"), "적채": ("13", "05"), "쑥갓": ("10", "12"), "갓": ("10", "13"), "셀러리": ("13", "04"), "치커리": ("13", "03"),
    "근대": ("10", "14"), "콜라비": ("13", "14"), "로메인": ("13", "28"), "아욱": ("10", "15"), "비트": ("13", "11"), "고구마순": ("10", "19"),
    "양송이": ("17", "02"), "취나물": ("14", "01"), "연근": ("11", "05"), "케일": ("13", "07"), "만가닥": ("17", "06"), "우엉": ("11", "04"),
}
here = os.path.dirname(os.path.abspath(__file__))


def cells(tr):
    return [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, flags=re.S)]


def fetch(s, e, L, M):
    q = urllib.parse.urlencode({"startDate": s, "endDate": e, "whsalCd": "", "cmpCd": "", "largeCd": L, "midCd": M, "smallCd": ""})
    t = urllib.request.urlopen(urllib.request.Request(URL + "?" + q, headers=UA), timeout=90).read().decode("utf-8", "ignore")
    out = {}
    for tb in re.findall(r"<table.*?</table>", t, flags=re.S):
        if "단가" not in tb:
            continue
        rows = [cells(tr) for tr in re.findall(r"<tr.*?</tr>", tb, flags=re.S)]
        head = rows[0][1:]; get = {r[0]: r[1:] for r in rows[1:] if r}
        p_ = get.get("단가(원)", [])
        for i, d in enumerate(head):
            if i < len(p_) and p_[i] not in ("", "-"):
                out[d] = float(p_[i].replace(",", ""))
        break
    return out


def main():
    a = sys.argv[1:]
    sub = a[a.index("--dir") + 1] if "--dir" in a else "truth_final"
    truth = {}
    for p in sorted(glob.glob(os.path.join(here, sub, "*", "*", "*.csv"))):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            truth[(r["series"], r["date"])] = float(r["price_raw"])
    if not truth:
        print(f"{sub}/ 가 비어 있습니다"); return 1
    d0 = a[a.index("--from") + 1] if "--from" in a else min(d for _, d in truth)
    d1 = a[a.index("--to") + 1] if "--to" in a else max(d for _, d in truth)
    want = {k: v for k, v in truth.items() if d0 <= k[1] <= d1}
    ok = bad = rev = 0; nocode = set()
    for s in sorted({k[0] for k in want}):
        if s not in CODE:
            nocode.add(s); continue
        days = sorted(d for (x, d) in want if x == s)
        a_ = date.fromisoformat(days[0])
        got = {}
        while a_.isoformat() <= days[-1]:   # 14일씩
            b_ = min(a_ + timedelta(days=13), date.fromisoformat(days[-1]))
            try:
                got.update(fetch(a_.isoformat(), b_.isoformat(), *CODE[s]))
            except Exception as e:
                print(f"받기 실패 {s} {a_}~{b_}: {e!r}"[:200])
            time.sleep(3)
            a_ = b_ + timedelta(days=1)
        for d in days:
            mine, pub = want[(s, d)], got.get(d)
            if pub is None:
                bad += 1; print(f"FAIL {s} {d}: aT 화면에 값 없음 (truth {mine})")
            elif abs(pub - mine) <= 0.005 * pub:
                ok += 1
            else:
                rev += 1; print(f"정정 의심 {s} {d}: aT 지금 {pub} · truth(기록 당시) {mine} · 차 {100 * (mine / pub - 1):+.2f}%")
    if nocode:
        print("코드 없는 품목(건너뜀):", ", ".join(sorted(nocode)))
    print(f"PASS {ok} / FAIL {bad}  (정정 의심 {rev} — 기록 뒤 aT 가 값을 고쳤는지 따로 확인)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
