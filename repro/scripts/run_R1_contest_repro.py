"""2024 농산물 가격예측 경진대회 문제 재현 — 사전등록 farmtempo_농넷대회_재현_사전등록_20261003.md 그대로 실행."""
import json, sys, hashlib, time
from pathlib import Path
import numpy as np, pandas as pd, torch

ROOT = Path(__file__).resolve().parent.parent   # [재현판] 경로만 꾸러미 안으로
HERE = ROOT / "out"; HERE.mkdir(exist_ok=True)
DOC = ROOT / "prereg/R1_contest_repro_prereg_20261003.md"
OUT = HERE / "R1_rerun.json"
SHA = hashlib.sha256(DOC.read_bytes()).hexdigest()
H = 3
Y0 = 2009

# ── 순 패널 ─────────────────────────────────────────────
D = pd.read_csv(ROOT / "data/contest10_series.csv.gz", dtype={"date": str})
D["date"] = pd.to_datetime(D["date"])
D = D.groupby(["series", "group", "date"], as_index=False)["price"].mean()   # 같은 날 여러 품종 → 평균
D["dek"] = (D.date.dt.year - Y0) * 36 + (D.date.dt.month - 1) * 3 + np.minimum((D.date.dt.day - 1) // 10, 2)
g = D.groupby(["series", "group", "dek"])["price"].agg(["mean", "count"]).reset_index()
g.loc[g["count"] < 3, "mean"] = np.nan
NDEK = (2025 - Y0 + 1) * 36
SER = sorted(g.series.unique())
GROUP = dict(zip(g.series, g.group))
V = {s: np.full(NDEK, np.nan) for s in SER}
for r in g.itertuples():
    if r.dek < NDEK:
        V[r.series][r.dek] = r.mean
yr = lambda k: Y0 + k // 36

# ── 칸 만들기 ───────────────────────────────────────────
cells = []   # (series, T, h, y)
for s in SER:
    v = V[s]
    for T in range(NDEK - 1):
        if np.isnan(v[T]):
            continue
        for h in range(1, H + 1):
            k = T + h
            if k >= NDEK or np.isnan(v[k]) or yr(k) < 2023:
                continue
            cells.append((s, T, h, v[k]))
C = pd.DataFrame(cells, columns=["series", "T", "h", "y"])
C["year"] = (C["T"] + C["h"]).map(yr)
C["group"] = C.series.map(GROUP)

# ── N, S ────────────────────────────────────────────────
def last_obs(v, T):
    w = v[: T + 1]
    i = np.where(~np.isnan(w))[0]
    return w[i[-1]]

def seas(v, T, h, n):
    r = []
    for y in range(1, 6):
        a, b = T - 36 * y, T - 36 * y + h
        if a >= 0 and not np.isnan(v[a]) and not np.isnan(v[b]) and v[a] > 0:
            r.append(v[b] / v[a])
    return n * np.median(r) if len(r) >= 2 else n

C["N"] = [last_obs(V[s], T) for s, T in zip(C.series, C["T"])]
C["S"] = [seas(V[s], T, h, n) for s, T, h, n in zip(C.series, C["T"], C.h, C.N)]

# ── C: Chronos-2 ────────────────────────────────────────
from chronos import BaseChronosPipeline
dev = "mps" if torch.backends.mps.is_available() else "cpu"
pipe = BaseChronosPipeline.from_pretrained("amazon/chronos-2", revision="29ec3766d36d6f73f0696f85560a422f50e8498c", device_map=dev)  # [재현판] 원 실행이 기록한 리비전 고정
try:
    from huggingface_hub import model_info
    revision = model_info("amazon/chronos-2").sha
except Exception as e:  # noqa: BLE001
    revision = f"unknown ({e})"

def ctx(v, T):
    w = pd.Series(v[: T + 1])
    first = w.first_valid_index()
    return torch.tensor(w.loc[first:].interpolate(limit_area="inside").to_numpy(), dtype=torch.float32)

origins = C[["series", "T"]].drop_duplicates().reset_index(drop=True)
t0 = time.time()
preds = {}
B = 128
for i in range(0, len(origins), B):
    chunk = origins.iloc[i : i + B]
    inputs = [ctx(V[s], T) for s, T in zip(chunk.series, chunk["T"])]
    q, _ = pipe.predict_quantiles(inputs, prediction_length=H, quantile_levels=[0.5], batch_size=B)
    for (s, T), x in zip(zip(chunk.series, chunk["T"]), q):
        preds[(s, T)] = x[0, :, 0].float().cpu().numpy()
print(f"chronos {len(origins)} origins {time.time()-t0:.0f}s", file=sys.stderr)
C["C"] = [preds[(s, T)][h - 1] for s, T, h in zip(C.series, C["T"], C.h)]
C["E"] = (C["C"] + C["S"]) / 2
for a in "NSCE":
    C["e" + a] = (C.y - C[a]).abs() / C.y

# ── 검정 ────────────────────────────────────────────────
P = C[C.year.isin([2023, 2024])].copy()
rng = np.random.default_rng(20261003)
Ts = np.sort(P["T"].unique())

def boot(other):
    d = (P["e" + other] - P["eC"]).to_numpy()
    by = pd.Series(d).groupby(P["T"].to_numpy())
    sums, cnts = by.sum().reindex(Ts).to_numpy(), by.count().reindex(Ts).to_numpy()
    idx = rng.integers(0, len(Ts), size=(10000, len(Ts)))
    bm = sums[idx].sum(1) / cnts[idx].sum(1)
    return float(d.mean()), float((bm <= 0).mean()), [float(np.percentile(bm, 2.5)), float(np.percentile(bm, 97.5))]

res_h = {}
for name, other in [("H-D1", "N"), ("H-D2", "S")]:
    dbar, p, ci = boot(other)
    yrs = {int(y): float((g["e" + other] - g["eC"]).mean()) for y, g in P.groupby("year")}
    res_h[name] = {"vs": other, "d_mean": dbar, "p_raw": p, "ci95": ci, "by_year": yrs}
ps = sorted(res_h, key=lambda k: res_h[k]["p_raw"])
m = len(ps)
prev = 0.0
for j, k in enumerate(ps):
    adj = min(1.0, max(prev, (m - j) * res_h[k]["p_raw"]))
    res_h[k]["p_holm"] = adj
    prev = adj
for k, r in res_h.items():
    r["adopt"] = bool(r["d_mean"] >= 0.005 and r["p_holm"] < 0.05 and all(v > 0 for v in r["by_year"].values()))

def acc(df):
    return {a: round(1 - float(df["e" + a].mean()), 4) for a in "NSCE"} | {"n": int(len(df))}

report = {
    "prereg_doc_sha256": SHA, "model": "amazon/chronos-2", "revision": revision, "device": dev,
    "hypotheses": res_h,
    "accuracy_1_minus_nmae": {
        "primary_2023_2024": acc(P),
        "primary_by_group": {k: acc(g) for k, g in P.groupby("group")},
        "primary_by_h": {int(k): acc(g) for k, g in P.groupby("h")},
        "primary_by_year": {int(k): acc(g) for k, g in P.groupby("year")},
        "primary_by_series": {k: acc(g) for k, g in P.groupby("series")},
        "aux_2025": acc(C[C.year == 2025]),
        "aux_2025_by_group": {k: acc(g) for k, g in C[C.year == 2025].groupby("group")},
    },
    "n_origins_primary": int(len(Ts)),
}
OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1))
C.to_csv(HERE / "dacon_repro_cells.csv.gz", index=False)
print(json.dumps(report, ensure_ascii=False, indent=1))
