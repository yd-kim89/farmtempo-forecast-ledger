# 과거 재현 시험 꾸러미 (2026-12-23 게시)

이 폴더는 팜템포가 **과거 자료로 한 예측 시험 2건**을 누구나 다시 돌려 볼 수 있게 묶은 것입니다.
저장소의 나머지(봉인 원장)는 "결과가 나오기 전에 냈다"는 것을 증명하는 **전진 기록**이고, 이 폴더는 그보다 **표본이 큰 과거 재현**입니다. 둘은 증거의 종류가 다르니 나눠서 읽어 주세요.

| | 이 폴더(과거 재현) | 저장소 나머지(봉인 원장) |
|---|---|---|
| 무엇을 증명하나 | 공개된 방법·자료로 같은 숫자가 다시 나오는지 | 예측을 결과 전에 냈는지 + 그 성적 |
| 표본 | 큼(아래 표) | 2026-12-10부터 하루씩 쌓임 |
| 약점 | 사전등록 해시가 **팜템포 내부에만** 기록됐다(제3자 시각 증명 없음). 이 폴더를 올린 날은 2026-12-23 | 아직 표본이 작음 |

## 두 시험

| | R1 — 2024 농산물 가격예측 대회(농넷) 문제 재현 | R2 — 처음 보는 품목 판정 |
|---|---|---|
| 사전등록 | `prereg/R1_contest_repro_prereg_20261003.md` | `prereg/R2_new_items_prereg_20261117.md` |
| 문제 | 대회 10품목, 원점 순(10일) → 다음 1~3순 평균 가격 | 같은 문제 정의, 대회 품목을 뺀 KAMIS 품목. 판정 16품목·20계열 |
| 판정 구간 | 과녁 2023-01 ~ 2024-12 (보조 2025) | 과녁 2025-01 ~ 2026-10 |
| 팔 | N 직전 순 · S 계절 비율 · C Chronos-2(학습 없음) · E (C+S)/2 | N · S · C · **B**(품목 성격 × 지평별 N·S·C 고정 가중) |
| 지표 | 1 − NMAE (칸 오차 \|y−ŷ\|/y 단순 평균) | 같음 |
| 판정 규칙 | 원점 블록 부트스트랩 10,000회, Holm 보정, 채택 조건 3개 | 원점 블록 부트스트랩 10,000회, 95% 하한 > 0 · 해마다 > 0 |

### 팜템포가 기록한 결과와, 2026-12-23 이 꾸러미로 다시 돌린 결과

| | 원래 실행 | 이 꾸러미로 다시 돌림 |
|---|---|---|
| R1 주 구간 N / S / C | 90.30% / 90.86% / 91.76% (칸 2,142) | 90.25% / 90.78% / 91.81% (칸 2,148) |
| R1 가설 H-D1(C가 N보다 나음)·H-D2(C가 S보다 나음) | 둘 다 채택 | 둘 다 채택 |
| R2 판정 N / S / C / B | 87.50% / 88.83% / 90.58% / 90.67% (칸 3,960) | **똑같음** |
| R2 H-NW4a(B가 C보다 나음) | 채택, 차 +0.089%p [+0.002, +0.17] | **똑같음** |

- **R1 차이의 이유:** 원래 실행(2026-10-03)에 쓴 가격 추출본은 남아 있지 않다. 이 꾸러미의 `contest10_series.csv.gz` 는 2026-11-16 에 같은 정의로 다시 뽑은 것이라 칸이 6개 많고, 2025 보조 구간은 그 사이 자료가 늘어 값이 다르다(원래 91.39% → 다시 89.89%, 보조라 판정과 무관). 기초 모델 리비전은 원래 실행이 기록한 `29ec3766`으로 고정했다.
- **R2 는 원래 실행과 같은 추출본**이라 모든 숫자가 같다.

## 다시 돌리는 법

```bash
pip install chronos-forecasting==2.3.2 torch==2.14.0 pandas==3.0.6 numpy==2.5.3   # 2026-12-23 다시 돌릴 때 쓴 판
python scripts/run_R1_contest_repro.py    # 약 1분(Apple M 계열 mps). 결과 out/R1_rerun.json
python scripts/run_R2_new_items.py        # 약 5분(cpu). 결과 out/R2_rerun.json
```
- 처음 실행 때 Hugging Face 에서 `amazon/chronos-2` 가중치를 받는다.
- `scripts/original_*.py` 는 원래 실행한 스크립트 그대로다. `run_*.py` 와의 차이는 **파일 경로와 리비전 고정뿐**이며 `scripts/CHANGES.diff` 에 전부 있다.
- R2 스크립트는 실행 전 사전등록 문서의 해시가 기록된 값과 같은지 스스로 확인한다.

## 사전등록 문서 확인

```bash
cd prereg && shasum -a 256 *.md && cat *.sha256.recorded
```
- 두 문서는 결과 절을 덧붙이기 **전** 상태로 잘라 올렸다(R1 앞 5,993바이트, R2 앞 4,624바이트). 잘라 낸 본문의 해시가 실행 당시 기록한 해시(R1 `6aa46270…`, R2 `55e3055a…`)와 같다. 결과 절은 `results/*.json` 에 있다.
- 사전등록 문서에는 내부 작업 기록(서버 경로·대표 지시 문구)이 그대로 남아 있다. 고치면 해시가 달라지므로 손대지 않았다.

## 가격 자료가 원천과 같은지 확인 (팜템포 자료를 믿지 않는 확인)

`data/*.csv.gz` 의 가격은 KAMIS(한국농수산식품유통공사 농산물유통정보) Open API `dailyPriceByCategoryList` 의 전국 평균 **상품** 등급 당일 가격(`dpr1`)이다. 본인 KAMIS 인증키(무료 신청)로 무작위 줄을 원천과 대조할 수 있다.

```bash
export KAMIS_CERT_KEY=...  KAMIS_CERT_ID=...
python3 spot_check_kamis.py --n 40 --seed <원하는 수>
```
- 팜템포가 2026-12-23 시험으로 8줄(seed 7)을 대조했을 때 8줄 모두 같았다. 검토자는 시드를 직접 정해 주세요.
- 품목·품종·등급 코드는 `data/kamis_codes.csv`.

## 파일
| 파일 | 내용 |
|---|---|
| `data/contest10_series.csv.gz` | 대회 10품목 일별 가격(series, group, date, kind, price) |
| `data/new_items36_series.csv.gz` | 대회 품목 밖 36계열(31품목) 일별 가격(series="품목\|품종", date, price) |
| `data/split.json` | R2 품목 나누기(고르기 15 · 판정 16, 결과 보기 전 고정) |
| `data/kamis_codes.csv` | 계열별 KAMIS 코드 |
| `prereg/` | 사전등록 문서(결과 절 앞까지)와 실행 당시 기록한 해시 |
| `results/` | 원래 실행 결과 JSON |
| `scripts/` | 원래 스크립트 · 꾸러미용 스크립트 · 차이 |

## 이 숫자를 어떻게 읽어야 하나
- R1 은 대회 표본·가중치·정답·환산식이 공개되지 않아 **같은 정의로 다시 만든 시험**이다. 대회 가락 경락 5품목은 KAMIS 도매로 근사했다. 그래서 "대회 우승보다 낫다/못하다"로 읽으면 안 된다.
- R1 에서 단순한 직전 순 값만으로도 90.3%가 나온다. 이 지표에서는 기준선이 높으니 차이(%p)를 함께 봐 주세요.
- R2 의 B 가 C 보다 나은 폭은 0.09%p 로 작다.
- 모두 과거 자료로 한 시험 성적이라 앞으로의 성적을 보장하지 않는다. 예측은 참고용이며, 사고팔기 판단은 사람이 한다.

---

**English summary.** Two retrospective forecasting tests (R1: a re-creation of the 2024 Korean produce price-forecasting contest task; R2: a held-out set of 16 unseen KAMIS items) with the price data, original scripts, path-only rerun scripts, the preregistration texts (truncated to the bytes whose SHA-256 was recorded before each run), the original result JSONs, and a script to spot-check the price data against the KAMIS Open API with the reviewer's own key. A 2026-12-23 rerun reproduced R2 exactly and R1 within ±0.08 pp on the primary window (the original R1 data snapshot no longer exists; a later re-extraction is shipped). The preregistration hashes were recorded internally only, so unlike the sealed ledger in the rest of this repository, these tests do not carry third-party timestamp proof.

출처: KAMIS 농산물유통정보 Open API (https://www.kamis.or.kr)
