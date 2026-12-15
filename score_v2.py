#!/usr/bin/env python3
"""팜템포 공개 예측 채점기 score-v2 — 표준 라이브러리만 씁니다. 규칙은 SCORING_v2.md.
score-v1(score.py)과 계산은 같고, 정답만 truth_final/(과녁일 7일 뒤 확정한 최신 값)을 씁니다.

    python3 score_v2.py                 # 표로 출력
    python3 score_v2.py --csv out.csv   # 품목×며칠 앞 표를 CSV 로
    python3 score_v2.py --raw           # 보정 전 원값(price_raw)으로 채점(마늘 진주 보정 등 빼고)

공개된 예측 본문(preds/)과 정답 가격(truth_final/)만 읽습니다. 정답 가격은 거르지 않은 원값입니다.
"""
import csv, glob, json, os, sys
from collections import defaultdict

VER = "score-v2"
here = os.path.dirname(os.path.abspath(__file__))
# 원장별 점 예측 칸 · 띠 칸
POINT = {"screen7d": "pred_h", "extraA_fruit": "m12f"}
BAND = {"screen7d": ("band_lo", "band_hi")}


def load_truth(raw=False):
    t = {}
    for p in glob.glob(os.path.join(here, "truth_final", "*", "*", "*.csv")):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            t[(r["ledger"], r["series"], r["date"])] = float(r["price_raw" if raw else "price"])
    return t


def load_preds():
    """같은 (원장, 원점, 품목, 모델, 며칠 앞) 이 여러 번 발행되면 마지막 발행만 쓴다(원장 규칙과 같음)."""
    last = {}
    for p in sorted(glob.glob(os.path.join(here, "preds", "*", "*", "*", "*", "*.csv"))):
        led = os.path.basename(p)[:-4]
        for r in csv.DictReader(open(p, encoding="utf-8")):
            k = (led, r["origin"], r["series"], r.get("model", ""), r["h"])
            if k not in last or r["issued_at"] >= last[k]["issued_at"]:
                r["_ledger"] = led
                last[k] = r
    return list(last.values())


def main():
    T, P = load_truth("--raw" in sys.argv), load_preds()
    acc = defaultdict(lambda: {"n": 0, "e_m": 0.0, "e_b": 0.0, "win": 0, "tie": 0, "band_n": 0, "band_in": 0})
    wait = miss = 0
    for r in P:
        led = r["_ledger"]; col = POINT.get(led, "pred")
        try:
            pred, base = float(r[col]), float(r["base"])
        except (KeyError, ValueError):
            continue
        y = T.get((led, r["series"], r["target_date"]))
        if y is None:
            if os.path.exists(os.path.join(here, "truth_final", r["target_date"][:4], r["target_date"][5:7], r["target_date"][8:10] + ".csv")):
                miss += 1   # 그날 정답 파일은 있는데 이 품목 값이 없음(휴장·미집계)
            else:
                wait += 1   # 정답 파일이 아직 없음(과녁일+7일 뒤 공개)
            continue
        em, eb = abs(pred - y) / y, abs(base - y) / y
        for key in ((led, "전체", r["h"]), (led, r["series"], r["h"]), (led, r["series"], "전체"), (led, "전체", "전체")):
            a = acc[key]; a["n"] += 1; a["e_m"] += em; a["e_b"] += eb
            a["win"] += em < eb; a["tie"] += em == eb
            if led in BAND and r.get(BAND[led][0]) and r.get(BAND[led][1]):
                a["band_n"] += 1; a["band_in"] += float(r[BAND[led][0]]) <= y <= float(r[BAND[led][1]])
    out = []
    for (led, s, h), a in sorted(acc.items(), key=lambda kv: (kv[0][0], kv[0][1] != "전체", kv[0][1], kv[0][2] != "전체", int(kv[0][2]) if kv[0][2] != "전체" else 0)):
        n = a["n"]; mm, mb = a["e_m"] / n * 100, a["e_b"] / n * 100
        out.append(dict(ledger=led, series=s, h=h, n=n, mape_model=round(mm, 3), mape_last=round(mb, 3), diff_pp=round(mb - mm, 3),
                        model_better_share=round(a["win"] / n, 3), band80_cover=round(a["band_in"] / a["band_n"], 3) if a["band_n"] else ""))
    if "--csv" in sys.argv:
        dst = sys.argv[sys.argv.index("--csv") + 1]
        with open(dst, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(out[0]) if out else ["ledger"]); w.writeheader(); w.writerows(out)
    print(f"{VER} · 채점 칸 {sum(a['n'] for (l, s, h), a in acc.items() if s == '전체' and h == '전체')} · 정답 대기 {wait} · 정답 없음 {miss}")
    print("원장 / 며칠 앞 / 칸 / 오차율(예측) / 오차율(직전 값) / 차(%p, +면 예측이 나음) / 예측이 나은 칸 비율 / 80% 띠 포함률")
    for o in out:
        if o["series"] == "전체":
            print(f"{o['ledger']:13s} {o['h']:>4s} {o['n']:6d} {o['mape_model']:8.2f}% {o['mape_last']:8.2f}% {o['diff_pp']:+7.2f} {o['model_better_share']:6.1%} {o['band80_cover'] if o['band80_cover'] != '' else '-'}")
    # 빠진 발행: 그 원장이 발행한 원점인데 이 품목만 예측이 없는 경우(급등 거르기·자료 멈춤 등). 성적에서 빠진 칸이므로 함께 본다.
    org, have = defaultdict(set), defaultdict(set)
    for r in P:
        org[r["_ledger"]].add(r["origin"]); have[(r["_ledger"], r["series"])].add(r["origin"])
    gaps = []
    for (led, s), os_ in sorted(have.items()):
        lost = sorted(o for o in org[led] if min(os_) <= o and o not in os_)
        if lost:
            gaps.append(f"{led}.{s} {len(lost)}원점({lost[0]}~{lost[-1]})")
    print("빠진 발행(첫 발행 뒤 원점 기준): " + (" · ".join(gaps) if gaps else "없음"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
