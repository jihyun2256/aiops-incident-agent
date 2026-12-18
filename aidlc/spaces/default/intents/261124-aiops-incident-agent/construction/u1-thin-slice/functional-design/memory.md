<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations

- 2026-12-18T05:59:02Z — 닫힘을 상태 값이 아니라 closedAt 값으로 표현; 상태 전환 표의 "닫힘"을 마지막 라벨을 유지한 채 closedAt이 채워지는 것으로 읽었다. 닫힌 장애도 마지막 라벨을 보여 줄 수 있다.
- 2026-12-18T05:59:02Z — Q6의 닫기 조건에 [복구 실패]와 [승인 대기]가 없어 스크립트로만 닫히는 것으로 읽었다; 사람이 정한 목록(분석 실패, 직접 대응 필요, 실행 실패)을 그대로 따랐다.
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations

- 2026-12-18T06:58:59Z — NFR Requirements 검토의 Minor(분석 대기)와 사람의 조건에 따라 분석 대기열을 저장소 상태로 옮겼다. AnalysisRun에 queuedAt, outcome queued, 실패 사유 queue_full과 queue_timeout을 더하고 BR3.6(대기와 상한 10건, 5분 초과), BR3.7, BR7.7(재시작 때 running은 [분석 실패], queued는 이어서 시작), W2 1단계, W8 1단계, 상태 전환 표 T4를 고쳤다. 상한 초과의 표시는 [직접 대응 필요]가 아니라 [분석 실패](사유 queue_full, 스레드에 "직접 대응 필요")로 정했다; [직접 대응 필요]는 "분석 완료, 조치 없음"의 상태라서다.

- 2026-12-18T06:50:00Z — 사람이 알림 도착 지연의 시작점(startsAt) 저장을 확인해 달라고 해서 READY 뒤에 한 번 더 고쳤다. startsAt은 Incident.alertFiredAt에 이미 저장되지만 도착 시각을 정확히 알 수 없었다(alert_received는 enum에만 있고 쓰는 규칙이 없었고, incident_created의 at은 저장 시각이었다). BR1.1에 웹훅 수신 시각(receivedAt)을 AuditEntry(alert_received, alert_ignored_open_incident)의 at으로 쓰고 value에 startsAt을 담도록 했고, BR1.2와 BR1.3, W1에 반영했다. 분석이 Slack에 도착한 시각을 위해 AuditEntry 이벤트 proposal_posted를 추가했다(BR4.3, W3, entities.md).

- 2026-12-18T06:41:53Z — 2회차 검토가 READY였지만 사람이 요청해 READY 뒤에 파일을 고쳤다(3회차 검토 없음, 검토 결과와 다른 최종 내용이 있다). 고친 곳: (1) functional-spec.md ER 다이어그램과 대체 문장에서 Incident→Decision을 0..*로 (승인자별 Decision, R-02와 일치), (2) 상태 전환 표 T8과 W6 4단계에 "실행 완료 후 10분이 지나도록 3분 유지가 확정되지 않음"(진입 없음, 3분 전 이탈, 확정이 기한 초과) 경로 추가 (R-06), (3) W5 6단계의 "3~6단계 거부"를 "4~7단계"로, (4) rules.md BR5.16에 허용 목록을 읽지 못해 난 403은 BR5.13에 따라 다시 판정한다고 정정, (5) 제안: BR6.1에 부하 수치의 출처(docs/u0-verification.md 8단계 기록, deploy/target-app/loadgen.yaml)와 알림 조건(0.5건 초과)과 정상 조건(0.5건 이상)의 경계 표기 추가, BR2.1과 BR3.4와 BR5.7의 롤백 후보를 "최근 5개 이력(현재 포함) 중 현재를 뺀 최대 4개"로 통일, BR5.5와 entities.md AuditEntry에 이벤트 request_unauthorized 추가(토큰 값은 기록하지 않음).
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs

- 2026-12-18T05:59:02Z — LLM은 조치 종류만 고르고 대상과 값은 시스템이 채우도록 했다(BR3.4); LLM이 낸 값을 쓰면 승인-실행 일치 검증 전에 이미 값이 오염될 수 있어서다. 대신 롤백 값을 시스템이 직전 리비전으로 정하는 가정이 생긴다.
- 2026-12-18T05:59:02Z — 복구 확정 시 recovered_after_action과 natural_recovery를 실행 완료 시각의 지표 상태로 구분했다(BR6.6); 사람이 정한 세 값을 U1에서 판정할 수 있는 형태로 옮긴 것이다.
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions

- 2026-12-18T05:59:02Z — 알림 도착 10초 기준을 대상 앱 알림에 적용할지는 NFR Requirements에서 정한다; 알림 기준값은 U5 첫 회차 뒤 조정하는 것을 제안했다.
- 2026-12-18T05:59:02Z — ADR-009의 수정 내용을 decisions.md에 적는 일은 Code Generation의 문서 변경 단계로 미뤘다; 이미 승인된 inception 문서를 이 단계에서 직접 고치지 않았다.
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
