<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations

- 2026-12-18T06:48:23Z — 인셉션 NFR 11개를 모두 이 Unit에 배정했다(NFR1~NFR11); 이 Unit에서 해당 없는 것이 없고 U0의 NFR6.5, NFR2.1~NFR2.3, NFR7.6 이월 항목을 NFR6.1, NFR2.2~NFR2.5, NFR7.2로 받았다.
- 2026-12-18T06:48:23Z — NFR6.5(저장소 연결 수)는 U0 문서의 NFR6.5(U1 전체 측정 이월)와 번호가 같다; 단위가 달라 혼동은 없지만 번호를 겹쳐 썼다.
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs

- 2026-12-18T06:48:23Z — 저장소 접근은 SQLAlchemy 대신 psycopg 3와 직접 SQL로 정했다; 버전 비교 갱신과 트랜잭션 경계를 명시적으로 써야 하고 메모리를 아끼기 위해서다.
- 2026-12-18T06:48:23Z — 알림 웹훅에도 별도 공유 토큰을 쓰는 안(Q3 A)은 U0의 Alertmanager 설정과 Secret을 바꾼다; 비용 상한이 U2에 있어 가짜 알림 비용을 막으려는 선택이다.
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Deviations

- 2026-12-18T06:58:59Z — 검토가 READY였지만(Major 2건, Minor 5건 열림) 사람이 요청해 READY 뒤에 파일을 고쳤다(추가 검토 없음, 검토 결과와 다른 최종 내용이 있다). 고친 곳: (1) security-requirements.md NFR7.2를 서비스별 Secret과 설정 참조 표(에이전트, 실행 서비스, Alertmanager, 평가 도구)로 바꾸고 에이전트의 실행 토큰과 웹훅 토큰, 실행 서비스의 허용 목록 설정을 채움 [Major], (2) observability-requirements.md에 하드 제약 위반 집계 요구 NFR2.8을 추가하고 무승인 실행, 범위 밖 실행, 승인-실행 일치율의 세는 법을 C4 조회 전용 뷰로 U5가 읽게 함 [Major], (3) performance-requirements.md NFR4.1에 저장소 연결 5초와 질의 5초(임시 값)를 추가하고 열린 질문에 기록, NFR3.1에서 이 시간을 참조 [Minor], (4) NFR1.1에서 proposal_posted가 없는 장애를 목표 미달로 세어 분모에 포함, NFR1.2와 NFR1.4에 alert_ignored_open_incident 추가 [Minor], (5) NFR2.5 테스트에 에이전트 계정의 T6와 T6a 직접 시도 추가 [Minor], (6) NFR6.3을 저장소 상태(AnalysisRun queued)로 관리하는 대기열로 다시 씀: 분석 동시 3건, 대기열 상한 10건, 상한 초과는 [분석 실패](queue_full), 대기 5분 초과는 queue_timeout, 재시작해도 대기 요청이 남음 [Minor, 사람의 조건], (7) U1의 NFR6.4, NFR6.5를 NFR6.6, NFR6.7로 바꿔 U0 번호와 겹침을 해소 [Minor], (8) NFR5.1에 분석 동시 3건이 U2 이전의 비용 노출 상한이라는 문장 추가 [제안]. traceability.json의 NFR2와 NFR6 대상을 맞춤.
- 2026-12-18T06:58:59Z — 위 (6)에 맞춰 기능 설계의 AnalysisRun에 queuedAt, outcome queued, 실패 사유 queue_full과 queue_timeout을 더하고 BR3.6, BR3.7, BR7.7, W2, W8, T4를 고쳤다(기능 설계 memory.md에도 기록).

- 2026-12-18T06:58:59Z — 저장소 연결 5초와 질의 5초(NFR4.1)는 임시 값이다; 평가 회차 측정과 NFR3.1의 저장소 무응답 테스트 결과를 보고 조정한다.

- 2026-12-18T06:48:23Z — 이미지 반입 방식(kind load 또는 GHCR)과 태그 갱신 방식은 U0가 U1로 넘긴 항목이다; Infrastructure Design과 CI Pipeline에서 정한다.
- 2026-12-18T06:48:23Z — 저장소 수준 강제의 구체 방식(트리거, 역할 권한 등)은 NFR Design에서 정한다(Q4).
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
