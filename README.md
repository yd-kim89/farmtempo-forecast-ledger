# 팜템포 예측 봉인 기록 (FarmTempo forecast seal)

팜템포(FarmTempo)가 매일 내는 농산물 가격 예측을 **결과가 나오기 전에** 봉인해 두는 공개 저장소입니다.
예측을 낸 뒤 결과를 보고 고칠 수 없다는 것을 누구나 직접 확인할 수 있게 하려고 만들었습니다.

- 시작: 2026-12-10 (그 전 예측은 이 저장소로는 증명하지 않습니다)
- 운영: (주)아그리와이앤디 · https://farmtempo.com

## 어떻게 봉인하나

1. 예측이 나오면(월~토 오전) 새로 붙은 예측 줄을 파일로 묶고 sha256 해시를 계산합니다.
2. 해시 목록(`seals/YYYY/MM/DD/HHMM/manifest.json`)을 **바로** 이 저장소에 올립니다. 예측 숫자는 아직 올리지 않습니다.
3. 같은 목록을 [OpenTimestamps](https://opentimestamps.org)에 맡겨 비트코인 블록에 시각을 새깁니다(`manifest.json.ots`).
4. 각 manifest 에는 바로 앞 manifest 의 해시가 들어 있어, 중간 기록을 빼거나 바꾸면 사슬이 끊깁니다(`chain.txt`).
5. 그 묶음의 **과녁일이 모두 지나면** 예측 본문(`preds/…/*.csv`)을 같은 경로로 공개합니다.

공개된 본문의 해시가 봉인 당시 해시와 같으면, 그 예측은 봉인 시각 이전에 이미 있었던 것입니다.

## 직접 확인하는 법

```bash
git clone https://github.com/yd-kim89/farmtempo-forecast-ledger
cd farmtempo-forecast-ledger
python3 verify.py          # 해시 사슬 + 공개 본문 대조, 결과 줄: PASS n / FAIL n
```

봉인 시각(비트코인) 확인:

```bash
pip install opentimestamps-client
ots info   seals/2026/12/10/0940/manifest.json.ots   # 어느 블록에 들어갔는지
ots verify seals/2026/12/10/0940/manifest.json.ots   # 비트코인 노드가 있으면 완전 검증
```

또는 https://opentimestamps.org 에 `manifest.json` 과 `.ots` 파일을 끌어다 놓아도 됩니다.

## 시각 정밀도 — 정직하게

| 기록 | 정밀도 | 믿어야 하는 곳 |
|---|---|---|
| 이 저장소에 올라간 시각(GitHub) | 분 단위 | GitHub |
| 비트코인 블록 시각(OpenTimestamps) | 보통 제출 뒤 수 시간 이내 | 아무도 믿지 않아도 됨 |

예측은 월~토 오전(09~12시)에 나옵니다. 1일 앞 예측의 과녁일은 **발행 당일**이라, 비트코인 시각만으로는
수 시간 차이 안에서만 판단할 수 있습니다(이때는 GitHub 시각을 함께 보세요). 2일 앞 이상 예측은 과녁일이 다음 날 이후라
비트코인 시각만으로 충분합니다.

## 파일 설명

| 원장 이름 | 내용 |
|---|---|
| `screen7d` | 앱 화면 7일 예측(1~7일 앞) |
| `extraA_*`, `extraB_*` | 검증 중 표시로 공개하는 추가 품목 예측(1~7일 앞) |
| `decide` | 「살까/기다릴까」 구매 판단(매일 12:35 발행, 7일 뒤 기준 · 파일 이름 decide__issue_날짜.json · 2026-12-11부터) |
| `tempo_ref` | 템포 기준 가격 주간 값(예측 아님 · tempo-ref-v1 · 2027-01-01부터). 끝난 주 2개를 매일(월~토 09:25) 다시 계산해 값이나 포함 거래일 수가 바뀌면 `kind=revision` 줄을 더한다(지난 줄은 고치지 않음). 주 끝날이 지났으므로 봉인한 날 밤 본문 공개 |
| `tempo_ref_suff` | 기준 가격 자료 충분성(suff-v1 · 2027-01-01부터). 주마다 거래일 수와 주간 물량을 그 품목의 직전 52주 중앙값과 비교해 `ok`(40% 이상) · `thin` 주의(10~40%) · `insufficient` 부족(10% 미만 또는 거래일 3일 미만)으로 적는다. 기준 가격 값은 바꾸지 않는다. 「부족」 4주 연속 때 발행 중지 규칙은 있으나 공지 전이라 꺼져 있다(`halt_active=0`) |

주요 칸: `issued_at` 발행 시각(KST) · `origin` 기준일 · `series` 품목 · `h` 며칠 앞 · `target_date` 과녁일 ·
`base` 기준일 가격(원/kg) · `pred_*`/`pred`/`m12f` 예측값 · `input_sha256` 예측에 쓴 입력 자료 해시.

과녁 가격은 공공 자료(KAMIS 농산물 가격정보, 한국농수산식품유통공사 도매가격)입니다. 예측 성능 계산은 이 공개 자료와
공개된 예측 본문만으로 누구나 다시 할 수 있습니다.

## 이 저장소가 증명하지 않는 것

- 예측이 **맞는다**는 것. 증명하는 것은 "이 예측을 이 시각 이전에 냈다"는 것뿐입니다.
- 2026-12-10 이전의 예측.
- 원장에 적히지 않은 예측(앱에서 보이는 예측은 위 원장에서 나옵니다).

---

FarmTempo publishes daily produce price forecasts. Each batch is hashed and the hash list is pushed here immediately
and timestamped on Bitcoin via OpenTimestamps; the forecast rows themselves are revealed at the same path once every
target date in the batch has passed. Run `python3 verify.py` to check the hash chain and revealed files.

## 얼마나 맞았나 — 채점 (2026-12-15 추가)

- 채점 규칙: [`SCORING.md`](SCORING.md) · 채점기: `score.py`(표준 라이브러리만). 두 파일은 첫 본문 공개 전에 시각을 새겼고(`.ots`) 고치지 않습니다.
- 정답 가격: `truth/YYYY/MM/DD.csv` — 과녁일 이틀 뒤 밤에 한 번만 기록합니다. 값이 튄 날도 거르지 않습니다.
- 매일 밤 결과: `scores/latest.txt` · `scores/latest.csv`(직접 돌린 결과와 같아야 합니다).
- 직전 값(기준일 가격을 그대로 쓴 것)과 비교하고, 예측이 발행되지 않아 성적에서 빠진 날도 함께 셉니다.

## 긴 지평 원장과 공공기관 전망 비교 (2026-12-15 추가)

`preds/…/long/` 에 따로 둡니다(7일 예측 채점기 `score.py` 와 섞이지 않게). 본문은 각 원장의 과녁 기간이 끝난 뒤 공개합니다.

| 원장 이름 | 내용 | 판정 규칙 |
|---|---|---|
| `nw4l` | 순(열흘) 평균 가격 1~3순 앞(46계열) · 3·12·22일 발행 | `prereg/prereg_nw4l_20261117.md` · 판정 2027-11-15 뒤 |
| `krei` | 다음 달 배추·양파 가락 상품 월평균 · 매월 21일 발행. 한국농촌경제연구원(KREI) 농업관측과 **같은 정의** | `prereg/prereg_krei_20261010.md` · 판정 2028-01-15 |
| `krei_official` | KREI 농업관측 월보의 공식 전망치(공개 월보에서 옮겨 적은 값과 출처 쪽수) | 위와 같음 |
| `w2l` | 8~14일 앞 7일 예측 · 매주 목요일 발행 | `prereg/prereg_w2l_20261019.md` · 판정 2027-04-15 |

- `prereg/` 의 판정 규칙은 각 원장을 시작할 때 정한 그대로입니다(파일 해시 `*.sha256`). 이 저장소에 올린 시각은 2026-12-15 이므로, 그 전에 정했다는 것은 이 저장소로 증명하지 않습니다.
- `krei` 원장은 발행일(전달 21일)이 KREI 월보 발행일(그달 초)보다 열흘가량 이릅니다. 우리 쪽이 정보를 덜 가진 상태에서 낸 예측입니다.
- 이 원장들은 2026-12-15 이후 새로 붙는 줄부터 봉인합니다.

## 외부 검토 (2026-12-15 추가)

팜템포의 숫자를 믿지 않고 성적을 다시 계산하는 순서는 [`REVIEW.md`](REVIEW.md)에 있습니다.
정답 가격은 `rebuild_truth.py` 로 aT 도매시장 공개 화면에서 직접 받아 대조할 수 있습니다.
채점 규칙은 v1(`SCORING.md`, 정답=과녁일 이틀 뒤 값)과 v2(`SCORING_v2.md`, 정답=과녁일 7일 뒤 확정 값)를 모두 공개하며, 대외 인용은 v2 로 합니다. v2 를 만든 이유도 `SCORING_v2.md` 에 적었습니다.

## 과거 재현 시험 (2026-12-23 추가)

봉인 원장보다 표본이 큰 **과거 자료 시험 2건**(농넷 2024 대회 문제 재현 · 처음 보는 16품목 판정)의 자료·원래 스크립트·사전등록 문서·결과와 KAMIS 원천 대조 도구는 [`repro/`](repro/README.md)에 있습니다. 과거 재현은 사전등록 해시가 팜템포 내부에만 기록되어 있어, 봉인 원장과 달리 "결과 전에 냈다"는 제3자 증명은 없습니다.
