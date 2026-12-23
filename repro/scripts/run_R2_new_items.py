"""NW4 — 품목 성격(느림·빠름) × 지평별 N·S·C 섞기(B) · 처음 보는 16품목 2025-01~2026-10 판정.
사전등록 farmtempo_NW4_품목성격별섞기_다른품목판정_사전등록_20261117.md 그대로. 패널·N·S·C 식은 run_dacon_nw1.py 와 같음."""
import hashlib, itertools, json, os, sys, time
from pathlib import Path
import numpy as np, pandas as pd, torch
ROOT = Path(__file__).resolve().parent.parent   # [재현판] 경로만 꾸러미 안으로
CD = ROOT / "out"; CD.mkdir(exist_ok=True); W4 = ROOT / "data"
DOC = ROOT / "prereg/R2_new_items_prereg_20261117.md"; OUT = CD / "R2_rerun.json"
DRY = os.environ.get("NW4_DRY") == "1"
if DRY: OUT = W4 / "dry.json"
else:
    assert hashlib.sha256(DOC.read_bytes()).hexdigest() == DOC.with_name(DOC.stem + ".sha256.recorded").read_text().split()[0], "사전등록 sha 불일치"
    assert not OUT.exists(), "1회만"
H, Y0 = 3, 2009; REV = "29ec3766d36d6f73f0696f85560a422f50e8498c"
NDEK = (2026 - Y0 + 1) * 36; K_MAX = (2026 - Y0) * 36 + 9 * 3 + 2
dek = lambda d: (d.year - Y0) * 36 + (d.month - 1) * 3 + np.minimum((d.day - 1) // 10, 2)
yr = lambda k: Y0 + k // 36
SPLIT = json.load(open(W4 / "split.json"))
A = pd.read_csv(ROOT / "data/contest10_series.csv.gz", dtype={"date": str})[["series", "date", "price"]]; A["set"] = "contest"
B_ = pd.read_csv(W4 / "new_items36_series.csv.gz", dtype={"date": str}); nm = B_.series.str.split("|").str[0]
B_["set"] = np.where(nm.isin(SPLIT["select"]), "select", np.where(nm.isin(SPLIT["judge"]), "judge", "x")); assert (B_["set"] != "x").all()
D = pd.concat([A, B_]); D["date"] = pd.to_datetime(D["date"]); D = D.groupby(["series", "set", "date"], as_index=False)["price"].mean()
D["dek"] = dek(D.date.dt)
g = D.groupby(["series", "set", "dek"])["price"].agg(["mean", "count"]).reset_index(); g.loc[g["count"] < 3, "mean"] = np.nan
SER = sorted(g.series.unique()); SET = dict(zip(g.series, g["set"]))
V = {s: np.full(NDEK, np.nan) for s in SER}
for r in g.itertuples():
    if 0 <= r.dek < NDEK: V[r.series][r.dek] = r.mean
cells = []
for s in SER:
    v = V[s]
    for T in range(NDEK - 1):
        if np.isnan(v[T]): continue
        for h in range(1, H + 1):
            k = T + h
            if k > K_MAX or np.isnan(v[k]) or yr(k) < 2014: continue
            cells.append((s, T, h, v[k]))
C = pd.DataFrame(cells, columns=["series", "T", "h", "y"]); C["year"] = (C["T"] + C["h"]).map(yr); C["set"] = C.series.map(SET)
def last_obs(v, T):
    w = v[: T + 1]; i = np.where(~np.isnan(w))[0]; return w[i[-1]]
def seas(v, T, h, n):
    r = []
    for y in range(1, 6):
        a, b = T - 36 * y, T - 36 * y + h
        if a >= 0 and not np.isnan(v[a]) and not np.isnan(v[b]) and v[a] > 0: r.append(v[b] / v[a])
    return n * np.median(r) if len(r) >= 2 else n
C["N"] = [last_obs(V[s], T) for s, T in zip(C.series, C["T"])]; C["S"] = [seas(V[s], T, h, n) for s, T, h, n in zip(C.series, C["T"], C.h, C.N)]
print("cells", len(C), C.groupby("set").size().to_dict(), file=sys.stderr)

from chronos import BaseChronosPipeline
pipe = BaseChronosPipeline.from_pretrained("amazon/chronos-2", revision=REV, device_map="cpu")
def ctx(v, T):
    w = pd.Series(v[: T + 1]); first = w.first_valid_index(); return w.loc[first:].interpolate(limit_area="inside").to_numpy(dtype=np.float32)
origins = C[["series", "T"]].drop_duplicates(); preds = {}; t0 = time.time()
for s, grp in origins.groupby("series"):
    Ts = list(grp["T"]); inp = [{"target": ctx(V[s], T)} for T in Ts]
    for i in range(0, len(inp), 128):
        q, _ = pipe.predict_quantiles(inp[i:i + 128], prediction_length=H, quantile_levels=[0.5])
        for T, x in zip(Ts[i:i + 128], q): preds[(s, T)] = x[0, :, 0].float().cpu().numpy()
    print(s, f"{time.time() - t0:.0f}s", file=sys.stderr)
C["C"] = [preds[(s, T)][h - 1] for s, T, h in zip(C.series, C["T"], C.h)]

# ── 품목 성격 · 6벌 가중 (고르기 묶음 = select + contest, 과녁 ≤ 2024) ──
def vol(s):
    v = V[s][: (2025 - Y0) * 36]; ok = ~np.isnan(v[1:]) & ~np.isnan(v[:-1]); return float(np.median(np.abs(np.log(v[1:][ok] / v[:-1][ok]))))
VOL = {s: vol(s) for s in SER}; selS = [s for s in SER if SET[s] in ("select", "contest")]; THR = float(np.median([VOL[s] for s in selS]))
C["cls"] = np.where(C.series.map(VOL) > THR, "빠름", "느림")
GRID = [(a / 10, b / 10, round(1 - a / 10 - b / 10, 1)) for a in range(11) for b in range(11 - a)]   # (wN, wS, wC)
for a in ("N", "S", "C"): C["e" + a] = (C.y - C[a]).abs() / C.y
WSEL = {}; Y = C.y.to_numpy()
selm = C["set"].isin(["select", "contest"]) & (C.year <= 2024)
for (cl, h), gg in C[selm].groupby(["cls", "h"]):
    yy = gg.y.to_numpy(); err = {w: float(np.mean(np.abs(yy - (w[0] * gg.N + w[1] * gg.S + w[2] * gg.C).to_numpy()) / yy)) for w in GRID}
    best = min(err.values()); WSEL[(cl, h)] = max((w for w in GRID if err[w] <= best + 1e-12), key=lambda w: w[2])
C["B"] = [WSEL[(cl, h)][0] * n + WSEL[(cl, h)][1] * s_ + WSEL[(cl, h)][2] * c for cl, h, n, s_, c in zip(C.cls, C.h, C.N, C.S, C["C"])]
C["eB"] = (C.y - C.B).abs() / C.y
ARMS = ("N", "S", "C", "B")
wlog = {f"{cl}|{h}": dict(zip(("N", "S", "C"), w)) for (cl, h), w in WSEL.items()}
meta = {"threshold_vol": round(THR, 5), "cls": {s: ("빠름" if VOL[s] > THR else "느림") for s in SER}, "vol": {s: round(VOL[s], 5) for s in SER}, "weights": wlog}
print(json.dumps(meta["weights"], ensure_ascii=False), "thr", THR, file=sys.stderr)
JM = (C["set"] == "judge") & (C.year >= 2025)
if DRY:   # 판정 칸 성적은 보지 않음
    res = {"dry": True, "judge_cells": int(JM.sum()), "judge_series": int(C[JM].series.nunique()), "nan_judge": {a: int(C.loc[JM, a].isna().sum()) for a in ARMS}} | meta
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1)); print(json.dumps(res, ensure_ascii=False, indent=1)); sys.exit()
P = C[JM].copy(); rng = np.random.default_rng(20261003); Ts = np.sort(P["T"].unique())
def boot(a, b):
    d = (P["e" + a] - P["e" + b]).to_numpy(); by = pd.Series(d).groupby(P["T"].to_numpy())
    sums, cnts = by.sum().reindex(Ts).to_numpy(), by.count().reindex(Ts).to_numpy(); idx = rng.integers(0, len(Ts), size=(10000, len(Ts)))
    bm = sums[idx].sum(1) / cnts[idx].sum(1); return float(d.mean()), [float(np.percentile(bm, 2.5)), float(np.percentile(bm, 97.5))]
def judge(a, b):
    dm, ci = boot(a, b); yy = {int(y): round(float((g_["e" + a] - g_["e" + b]).mean()), 5) for y, g_ in P.groupby("year")}
    cond = {"① 95% 하한 > 0": ci[0] > 0, "② 2025·2026 모두 > 0": all(v > 0 for v in yy.values())}
    return {"d_mean": round(dm, 5), "ci95": [round(x, 5) for x in ci], "by_year": yy, "조건": cond, "판정": "채택" if all(cond.values()) else "기각"}
acc = lambda df: {a: round(1 - float(df["e" + a].mean()), 4) for a in ARMS} | {"n": int(len(df))}
Ha = judge("C", "B"); jN = judge("N", "B"); jS = judge("S", "B")
first = Ha["판정"] == "채택" and jN["ci95"][0] > 0 and jS["ci95"][0] > 0
bs = {k: acc(g_) for k, g_ in P.groupby("series")}
top = {k: v["B"] >= max(v["N"], v["S"], v["C"]) for k, v in bs.items()}
CT = C[(C["set"] == "contest") & (C.year >= 2025)]
res = {"prereg_doc_sha256": hashlib.sha256(DOC.read_bytes()).hexdigest(), "revision": REV,
       "H-NW4a C→B": Ha, "보고: N→B": jN, "보고: S→B": jS, "판 전체 1위": bool(first),
       "판정 품목별 B 1위": top, "B 1위 계열 수": f"{sum(top.values())}/{len(top)}",
       "accuracy_1_minus_nmae": {"judge_2025_2026": acc(P), "by_cls": {k: acc(g_) for k, g_ in P.groupby("cls")}, "by_h": {int(k): acc(g_) for k, g_ in P.groupby("h")},
                                 "by_year": {int(k): acc(g_) for k, g_ in P.groupby("year")}, "by_series": bs,
                                 "contest_2025_2026_참고(본 기간)": acc(CT), "contest_by_series": {k: acc(g_) for k, g_ in CT.groupby("series")}}} | meta
OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1)); print(json.dumps(res, ensure_ascii=False, indent=1))
