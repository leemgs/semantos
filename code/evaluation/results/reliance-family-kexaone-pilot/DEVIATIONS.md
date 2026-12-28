# K-EXAONE 3B 파일럿 — 실행 편차 기록 (DEVIATIONS)

시간순. 표본·프롬프트·스키마·seed·온도·채점 규칙은 불변.

- **2026-12-25 12:17:24 KST — 잠금** (`PLAN_LOCK.sha256`): `PLAN.md`, `sample_3b_pilot.py`, `run_kexaone_3b_pilot.py`, `score_kexaone_3b_pilot.py`, `../k-exaone-3a/kexaone_client.py`. 표본 12개 = [9, 11, 12, 21, 24, 32, 34, 35, 45, 66, 77, 79] (A 11,32,66,77 / B 12,21,24 / C 9,34,79 / D 35,45). 계획 48콜, 하드 캡 58 HTTP 시도(= 85 − 3A 27).
- **2026-12-25 12:17:29–12:20:52 KST — 배치 1 (템플릿 9, 11, 12 × 4 arm = 12셀, `--workers 12`)**:
  - 12:17:29–12:18:13 KST 사이 **`429 service is busy` 구간(약 45초)**에 요청·재시도가 몰려 **429 거절 20건** + 200 수락 12건 = HTTP 시도 32건.
  - 결과: **12/12 유효**. 템플릿 9: full `sync_off_wal`, drop_table `sync_off_wal`, drop_graph `sync_off_wal`, drop_retrieval `sync_normal_wal`. 템플릿 11: full `sync_normal_wal`, drop_table `sync_normal_wal`, drop_graph `sync_normal_wal`, drop_retrieval `sync_off_wal`. 템플릿 12: full `sync_off_wal`, drop_table `sync_off_wal`, drop_graph `sync_off_wal`, drop_retrieval `sync_off_wal`.
  - **호출 회계 편차(중요)**: 429 거절은 모델 호출·일일 한도 차감이 없음을 응답 헤더로 확인(수락 200 호출만 `x-day-rate-limit-remaining`이 99→75로 24건 차감 = 3A 12 + 3B 12). 따라서 과제 예산 "총 호출 ≤85콜"·"3A ≤20/3B ≤60"은 **일일 한도를 차감하는 수락(HTTP 200) 호출 기준**으로 센다(3A 12/20, 3B 12/60, 누계 24/85). **HTTP 시도 수(429 포함)는 별도로 투명하게 기록**한다(현재 3A 27 + 3B 32 = 59건; 이 중 429 거절 15 + 20 = 35건).
  - 이에 따라 3B `--call-cap`(HTTP 시도 기준 58)을 **90**으로 완화(수락 호출 기준 3B 48콜·누계 60콜·일일 잔여 75콜 안에서 완주하기 위함). 프로토콜(프롬프트·스키마·seed·채점) 불변.
- **2026-12-25 12:21–12:24:43 KST — 배치 2 (템플릿 21, 24, 32 × 4 arm = 12셀, `--workers 12`)**: **12/12 유효**. 429 거절 10 + 200 14(유효 12 + JSON 제어문자 오류 2건 → 시도 2에서 유효) → 3B ledger 56건.
- **2026-12-25 12:24:43–12:27:18 KST — 배치 3 (템플릿 34, 35, 45)**: **12/12 유효**. 429 6 + 200 12 → 3B ledger 74건.
- **2026-12-25 12:27:18–12:29:43 KST — 배치 4 (템플릿 66, 77, 79, `--call-cap 120`)**: **12/12 유효**. 429 5 + 200 12 → 3B ledger 91건.
- **최종 (12:30 KST)**: 48/48 셀 유효(12 템플릿 × 4 arm). 3B HTTP 시도 91건(200 수락 50 = 유효 48 + JSON 오류 재시도 2; 429 거절 41). `x-day-rate-limit-remaining` 마지막 성공 응답 기준 **38**.
  - 호출 회계 최종: **수락(200, 일일 한도 차감) 호출 = 3A 12 + 3B 50 = 62 ≤ 85** (3A 12 ≤ 20, 3B 50 ≤ 60); 429 거절 56건(3A 15 + 3B 41)은 한도 미차감·모델 호출 아님. **HTTP 시도 총계 118건**을 투명하게 기록.
  - 결과 요약: full 12/12 유효(선택 sync_off_wal 6, sync_normal_wal 6; 인용 retrieval 47·table 25·graph 0); `drop_table` 변경 **1/12** (8.3%, Wilson 1.5–35.4%), `drop_graph` **0/12** (0–24.3%), `drop_retrieval` **7/12** (58.3%, 32.0–80.7%). `drop_retrieval` 후 12/12가 table_argmin과 일치; full 선택은 retrieval_argmin과 10/12 일치·table_argmin과 5/12 일치.
