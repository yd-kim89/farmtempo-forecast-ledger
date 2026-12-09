#!/usr/bin/env python3
"""팜템포 예측 봉인 대조기 — 표준 라이브러리만 씁니다.

    python3 verify.py

1) chain.txt 순서대로 manifest 해시와 '이전 manifest 해시' 사슬이 끊기지 않았는지
2) 공개된 예측 파일(preds/…)의 sha256 이 봉인 당시 manifest 에 적힌 값과 같은지
를 확인합니다. 봉인 시각 자체는 각 manifest.json.ots 를 OpenTimestamps 로 확인하세요(README 참고).
"""
import hashlib, json, os, sys

here = os.path.dirname(os.path.abspath(__file__))
ok = fail = 0
waiting = 0


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def check(cond, msg):
    global ok, fail
    if cond:
        ok += 1
    else:
        fail += 1
        print("FAIL", msg)


prev = None
chain = os.path.join(here, "chain.txt")
lines = open(chain, encoding="utf-8").read().split("\n") if os.path.exists(chain) else []
for ln in filter(None, lines):
    _, msha, rel = ln.split(" ", 2)
    mp = os.path.join(here, rel)
    check(os.path.exists(mp), f"{rel} 없음")
    if not os.path.exists(mp):
        continue
    check(sha(mp) == msha, f"{rel} 해시가 chain.txt 와 다름")
    m = json.load(open(mp, encoding="utf-8"))
    if prev is not None:
        check(m.get("prev_manifest_sha256") == prev, f"{rel} 이전 해시 사슬 끊김")
    prev = msha
    check(os.path.exists(mp + ".ots"), f"{rel}.ots 없음")
    for f in m["files"]:
        p = os.path.join(here, f["file"])
        if os.path.exists(p):
            check(sha(p) == f["sha256"], f"{f['file']} 내용이 봉인 해시와 다름")
        else:
            waiting += 1

print(f"PASS {ok} / FAIL {fail}  (아직 공개 전 파일 {waiting}개 — 과녁일이 지나면 공개)")
sys.exit(1 if fail else 0)
