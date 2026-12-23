"""재현 꾸러미의 가격 자료를 KAMIS 공개 API 원천과 무작위로 대조한다(팜템포 자료를 믿지 않는 확인).

필요한 것: 검토자 본인의 KAMIS Open API 인증키(무료 신청, https://www.kamis.or.kr → 정보마당 → Open API).
  export KAMIS_CERT_KEY=...   KAMIS_CERT_ID=...
  python3 spot_check_kamis.py --n 40 --seed 1234

- 표준 라이브러리만 씀. 요청 사이 1.5초.
- 자료의 한 줄(계열·날짜·품종·가격)을 고르고, 같은 날 같은 분류·부류를 KAMIS dailyPriceByCategoryList 로 받아
  같은 품목·품종·등급(상품)의 당일 가격(dpr1)과 비교한다. 팜템포 수집기도 같은 요청·같은 필드를 썼다.
- KAMIS 가 나중에 값을 고쳤거나, 휴장일이라 다른 날짜 값을 돌려주면 「대조 불가」로 따로 센다.
"""
import argparse, csv, gzip, json, os, random, sys, time, urllib.parse, urllib.request
from pathlib import Path

U = "https://www.kamis.or.kr/service/price/xml.do"
ROOT = Path(__file__).resolve().parent / "data"
CONTEST_ITEM = {"건고추": "건고추", "사과": "사과", "배": "배", "상추": "상추", "깐마늘": "깐마늘(국산)",
                "감자": "감자", "무": "무", "배추": "배추", "양파": "양파", "대파": "파"}


def load_codes():
    m = {}
    with open(ROOT / "kamis_codes.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            m[(r["item_name"], r["kind_name"])] = r
    return m


def load_rows():
    rows = []
    with gzip.open(ROOT / "contest10_series.csv.gz", "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append(("contest10", CONTEST_ITEM[r["series"]], r["kind"], r["date"], float(r["price"])))
    with gzip.open(ROOT / "new_items36_series.csv.gz", "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            item, kind = r["series"].split("|", 1)
            rows.append(("new_items36", item, kind, r["date"], float(r["price"])))
    return rows


def num(s):
    s = (s or "").replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def fetch(cls, cat, day, key, cid):
    p = dict(action="dailyPriceByCategoryList", p_product_cls_code=cls, p_item_category_code=cat, p_country_code="",
             p_regday=day, p_convert_kg_yn="N", p_cert_key=key, p_cert_id=cid, p_returntype="json")
    for t in range(3):
        try:
            return json.loads(urllib.request.urlopen(U + "?" + urllib.parse.urlencode(p), timeout=60).read().decode("utf-8", "ignore"))
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(5 * (t + 1))
    raise err


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=None, help="고르기 시드(검토자가 정함)")
    ap.add_argument("--tol", type=float, default=0.0, help="허용 차이 비율(기본 0 = 같은 값)")
    a = ap.parse_args()
    key, cid = os.environ.get("KAMIS_CERT_KEY"), os.environ.get("KAMIS_CERT_ID")
    if not key or not cid:
        sys.exit("KAMIS_CERT_KEY · KAMIS_CERT_ID 환경 변수를 넣어 주세요(검토자 본인 키).")
    codes, rows = load_codes(), load_rows()
    rng = random.Random(a.seed)
    pick = rng.sample(rows, a.n)
    same = diff = na = 0
    for setname, item, kind, day, price in pick:
        c = codes[(item, kind)]
        j = fetch(c["cls"], c["cat"], day, key, cid)
        dd = j.get("data", {})
        it = dd.get("item") if isinstance(dd, dict) else None
        it = [it] if isinstance(it, dict) else (it or [])
        mmdd = day[5:7] + "/" + day[8:10]
        hit = [r for r in it if r.get("item_code") == c["item_code"] and r.get("kind_code") == c["kind_code"]
               and r.get("rank_code") == c["rank_code"] and mmdd in (r.get("day1") or "")]
        got = num(hit[0].get("dpr1")) if hit else None
        if got is None:
            na += 1; tag = "대조 불가"
        elif abs(got - price) <= a.tol * price:
            same += 1; tag = "같음"
        else:
            diff += 1; tag = f"다름({(got - price) / price:+.2%})"
        print(f"{setname:12s} {day} {item} {kind} 자료 {price:,.0f} · KAMIS {got if got is None else f'{got:,.0f}'} → {tag}", flush=True)
        time.sleep(1.5)
    print(f"\n같음 {same} / 다름 {diff} / 대조 불가 {na} (표본 {a.n}, seed {a.seed})")


if __name__ == "__main__":
    main()
