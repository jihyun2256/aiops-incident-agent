## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-18T06:48:56Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/security-requirements.md > NFR7.2 | NFR7.2는 에이전트가 참조할 Secret을 "자기 DB 계정, 웹훅 토큰, Slack 토큰, Bedrock 자격 증명"으로, 실행 서비스가 참조할 Secret을 "자기 DB 계정과 실행 토큰"으로 한정한다. 그러나 NFR2.3과 BR5.16에 따르면 에이전트가 실행 서비스(C3)를 호출할 때 실행 토큰을 Bearer 헤더로 보내야 하므로 에이전트도 실행 토큰을 참조해야 한다. 또한 NFR2.7은 실행 서비스가 실행 직전에 승인자 허용 목록을 다시 확인한다고 하는데, 허용 목록 설정(`secrets.env`에서 만든 값)을 실행 서비스가 어떤 방식으로 받는지가 NFR7.2의 목록에 없다. 이 목록 그대로 `scripts/check-secret-refs`를 만들면 정상 구성이 실패하거나, 개발자가 목록을 임의로 넓혀야 한다. | NFR7.2의 서비스별 Secret 참조 목록을 NFR2.3, NFR2.7, BR5.16과 맞게 고친다. 에이전트는 실행 토큰을 참조하고, 허용 목록 설정은 에이전트와 실행 서비스가 모두 받는 것으로 쓴다. Alertmanager가 웹훅 토큰 파일을 읽는 참조도 목록에 적는다. | New |
| R-02 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/observability-requirements.md > 지표와 점검, SLI와 SLO 표 (하드 제약 위반 건수) | 하드 제약 세 가지(무승인 실행 0건, 범위 밖 실행 0건, 승인 내용과 실행 내용 일치율 100%)의 실행 중 측정 방법이 정해져 있지 않다. "하드 제약 위반을 나타내는 지표는 0이어야 한다"와 SLI 표의 "하드 제약 위반 건수 0건"은 무엇을 위반으로 세는지 정의가 없다. 일치율은 기능 설계 BR5.12가 ExecutionRequest.decisionId가 가리키는 Decision의 finalValue와 ExecutionResult.observedValue의 비교로 정하는데, 이 NFR 문서 어디에도 그 값을 조회 전용 뷰(C4)로 평가 도구(U5)가 읽을 수 있어야 한다는 요구가 없다. 병합 조건(테스트)만 있고 평가 회차에서 0건과 100%를 보고서에 적을 근거가 요구사항으로 남아 있지 않다. | 세 가지 위반을 각각 정의한다. 예를 들어 Decision이 없거나 허용 목록 밖 승인자의 Decision에 연결된 ExecutionRequest 수, 화이트리스트 밖 값의 ExecutionRequest 수, finalValue와 observedValue가 다른 성공 기록 수. 이 값을 저장소 조회로 계산하고 C4 뷰에서 읽을 수 있어야 한다는 요구를 추가하며, 위 지표 항목이 같은 정의를 쓰게 한다. | New |
| R-03 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/performance-requirements.md > NFR4.1, reliability-requirements.md > NFR3.1 | NFR3.1은 "저장소 무응답"과 "허용 목록 읽기 실패"일 때 실행하지 않는 테스트를 요구하지만, NFR4.1의 제한 시간 목록에는 저장소(PostgreSQL) 질의와 연결 제한 시간이 없다. 시간 제한이 없으면 "무응답"이 언제 성립하는지 테스트가 정할 수 없고, 사람에게 알리는 시점도 불명확하다. 멈추는 쪽은 안전한 방향이다. | NFR4.1에 저장소 연결과 질의의 제한 시간 값과 설정 위치를 추가한다. | New |
| R-04 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/performance-requirements.md > NFR1.1, NFR1.2 및 observability-requirements.md > NFR1.4 | 1분 목표의 분모와 시각 출처가 불완전하다. (1) NFR1.1은 `proposal_posted`의 시각에서 `startsAt`을 뺀 값을 쓰는데, 분석 실패나 Slack 게시 실패로 `proposal_posted`가 없는 장애를 20건 중 목표 미달로 세는지 정의가 없다. (2) NFR1.2는 `alert_received`만 쓰지만, 열린 장애가 있어 무시된 알림은 `alert_ignored_open_incident`로 기록된다(entities.md AuditEntry 지연 계산 규칙). | NFR1.1에 `proposal_posted`가 없는 장애를 미달로 센다고 쓴다. NFR1.2와 NFR1.4가 두 이벤트 중 어느 것을 집계하는지 적는다. | New |
| R-05 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/security-requirements.md > NFR2.5 | NFR2.4는 [실행 중]에서 [실행 실패]로의 전환(T6)과 실행 성공 기록(T6a, version만 올림)도 실행 서비스 계정만 쓸 수 있다고 하지만, NFR2.5의 거부 테스트는 T5, ExecutionRequest와 ExecutionResult 쓰기, Decision 쓰기, manual_reset만 다루고 에이전트 계정의 T6와 T6a 시도는 없다. Q4 조건(에이전트 계정의 직접 T5 전환 실패 테스트)은 충족한다. | 에이전트 계정으로 T6와 T6a를 시도하면 실패하는 케이스를 NFR2.5에 추가한다. | New |
| R-06 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/scalability-requirements.md > NFR6.3 | "동시에 열린 장애는 최대 5건까지 처리한다"인데 6번째 장애가 생길 때 동작(거부, 대기, 기록만)이 없다. 알림을 조용히 버리면 NFR3의 "확인되지 않으면 사람에게 알린다"와 충돌할 수 있다. | 한도 초과 때의 동작을 정한다. 예를 들어 알림 웹훅이 5xx로 답해 Alertmanager가 재전송하게 하고 감사 기록을 남긴다. | New |
| R-07 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/scalability-requirements.md > NFR6.4, NFR6.5 및 performance-requirements.md > Sources | U1의 NFR6.4와 NFR6.5는 각각 저장소 규모와 연결 수를 뜻하지만 U0의 NFR6.4(디스크 여유)와 NFR6.5(전체 메모리 기준)와 번호가 같다. U0가 넘긴 전체 메모리 기준은 U1에서 NFR6.1로 옮겨졌고, NFR6.4 본문은 "U0의 NFR6.4 기준"을 그대로 가리켜 같은 번호가 두 뜻으로 쓰인다. | NFR6.4 본문과 Sources에서 U0 번호를 "U0 NFR6.4"처럼 Unit을 붙여 구분하고, 이월 대응(U0 NFR6.5 → U1 NFR6.1)을 한 줄로 적는다. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| traceability.json 직접 대조 (손으로 확인, `sensor-traceability`는 실행하지 않음) | PASS | NFR1~NFR11이 모두 coverage에 있고, 각 소번호가 문서에 한 번씩 존재하며 상위 ID 열도 맞다. 문서에 있는데 traceability.json에 빠진 소번호나 그 반대는 없다. |
| 기능 설계 대조 (BR 번호, 이벤트 이름, 응답 코드, 상태 라벨) | PASS | BR1.1, BR1.5, BR3.3, BR5.x, BR6.7, BR7.x, BR8.x와 `alert_received`, `proposal_posted`, `request_unauthorized`, 401/403/409/422/202, 상태 라벨 8종, T5, T6, T6a가 모두 일치한다. 시각 출처(`alert_received`, `proposal_posted`, `alertFiredAt`)는 entities.md와 일치한다. |
| U0 이월 항목 (NFR2.1, NFR2.2, NFR2.3, NFR6.5, NFR7.6) | PASS | NFR2.4(계정 셋), NFR2.3(토큰), NFR2.2와 NFR2.4(Decision 쓰기 분리), NFR6.1(전체 메모리 5GB), NFR7.2(Secret 분리)로 이어졌다. 번호 정리는 Minor 1건. |
| Q3와 Q4 조건 | PASS | 토큰 값은 `secrets.env`와 Secret으로만 다룬다(NFR7.1, NFR2.3). 저장소 수준 강제 방식은 NFR Design에서 정하고(NFR2.4), 에이전트 계정의 직접 전환 실패 테스트가 있다(NFR2.5, NFR9.3). |
| 구현 코드 포함 여부 | PASS | 요구사항과 기술 선택만 있고 코드는 없다. |

### Summary

번호 대응, 기능 설계와의 일치, Q&A 조건, U0 이월 항목은 확인되었고 구현 가능한 수준이다. 열린 Major는 Secret 참조 목록의 누락(NFR7.2)과 하드 제약 위반의 측정 정의 부재(Observability) 두 건이라 READY이며, 코드 생성 전에 두 건을 고치는 것을 권한다.

### Suggestions

- NFR5.1은 인셉션 NFR5의 건당 0.5달러 상한을 U1에서 적용하지 않고 U2로 넘긴다(rules.md BR3.x가 U2가 더한다고 기록). 기능 설계와는 일치하지만, 그 사이 NFR6.3의 분석 동시 3건이 비용 노출의 상한이라는 점을 NFR5.1에 한 줄 적으면 추적이 쉽다.
