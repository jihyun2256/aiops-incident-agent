# Observability Requirements: u1-thin-slice

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (NFR1, NFR7, NFR8, NFR10). 번호는 `NFR<n>`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-spec.md`와 `rules.md` (BR1.1, BR4.3, BR7.2, BR7.3, BR8.2)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (C4 조회 전용 뷰)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/tech-stack-decisions.md` (NFR8.2 UTC)
- `nfr-requirements-questions.md` Q1~Q6 [Q2] [Q6]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 요구사항

| ID | 상위 | 요구사항 | 대상 |
|----|------|----------|------|
| NFR1.4 | NFR1 | 지연을 측정하는 시각을 저장소에 남긴다. 알림 도착은 `alert_received`와 `alert_ignored_open_incident`(AuditEntry)의 시각이 웹훅 수신 시각이고 value에 `startsAt`이 있다. 분석 도착은 `proposal_posted`의 시각이 Slack 게시 성공 시각이고 value에 `startsAt`이 있다. 장애 기록의 `alertFiredAt`에도 `startsAt`이 저장된다. 지연은 각 시각에서 `startsAt`을 뺀 값이며 평가 도구(U5)가 조회 전용 뷰(C4)로 읽어 집계한다. [Q2] [Q6] | U1 |
| NFR2.8 | NFR2 | 하드 제약 위반은 저장소의 기록으로 세어 평가 도구(U5)가 조회 전용 뷰(C4)로 읽을 수 있어야 한다. (1) 무승인 실행 건수: ExecutionResult(또는 실행 성공 기록)가 있는데 그 decisionId의 Decision이 없거나 Decision의 decidedBy가 승인 당시 허용 목록에 없는 건수. (2) 범위 밖 실행 건수: ExecutionResult의 actionType, target, 값이 화이트리스트 검사(BR5.7)를 통과하지 못하는 건수. (3) 승인과 실행의 일치율: ExecutionRequest.decisionId가 가리키는 Decision의 finalValue와 ExecutionResult.observedValue를 비교한 일치 건수를 실행 건수로 나눈 값이며 관찰하지 못한 건("확인할 수 없음")은 일치로 세지 않는다 (BR5.12). 세 값은 Decision, ExecutionRequest, ExecutionResult, AuditEntry의 조회 전용 뷰만으로 계산할 수 있다. 실행 서비스가 거부한 시도(execution_rejected)와 미지원 승인(UNSUPPORTED_IN_U1)은 실행 건이 아니므로 세지 않는다. 판정 기준(0건, 100%)은 U5가 적용한다. | U1 (집계는 U5) |
| NFR8.1 | NFR8 | 모든 시각은 UTC 기준의 instant로 저장하고 PostgreSQL 서버와 서비스 프로세스의 시간대는 UTC로 둔다. 기간은 UTC 값끼리 빼서 계산하며 음수가 나오면 이상값으로 기록한다 (BR7.3). | U1 |
| NFR8.2 | NFR8 | 장애 기록은 장애 번호, 시각, 결정자, 값으로 조회할 수 있어야 한다. AuditEntry는 장애 번호와 시각, actor와 event 각각에 색인을 둔다. 한 번 쓴 감사 행은 바꾸거나 지우지 않는다 (BR7.2, BR7.4). | U1 |
| NFR10.1 | NFR10 | Slack 메시지의 상태는 색에만 의존하지 않고 글자 라벨을 항상 함께 표시한다. U1이 쓰는 라벨은 [분석 중], [분석 실패], [직접 대응 필요], [승인 대기], [실행 중], [복구 확인], [실행 실패], [복구 실패]이다. 승인 대상이 1순위임과 낮은 신뢰도 경고도 글자로 표시한다 (BR4.2, BR4.3). | U1 |

## 로그

- 서비스 로그는 한 줄에 JSON 한 건이다. 필드는 시각(UTC), 수준, 서비스 이름, 사건 이름, 장애 번호(있을 때), 요청 번호이다. 한 요청이 여러 서비스를 거치면 같은 요청 번호를 쓴다.
- 비밀 값, 토큰, 마스킹 전의 로그 내용, LLM 응답 본문, 사람이 입력한 값은 로그에 쓰지 않는다 (NFR7.1, BR8.2). 사유는 코드로 쓴다.
- 로그는 U0의 Loki가 수집하는 표준 출력으로만 내보낸다. [assumption]

## 지표와 점검

- 에이전트와 실행 서비스는 각각 `/metrics`(Prometheus 형식), `/healthz`, `/readyz`를 연다. Prometheus 수집 대상에 두 서비스를 추가하는 변경은 U1 Infrastructure Design에서 반영한다. [Q6]
- 지표는 다음을 포함한다: 알림 도착 지연, 분석 도착 지연(NFR1.1과 같은 정의), 분석 결과(성공, 실패와 사유), 승인 거부 건수(사유별: NOT_ALLOWED_USER, OUT_OF_WHITELIST, UNSUPPORTED_IN_U1, RECOMMENDATION_MISMATCH, STATE_CHANGED), 인증되지 않은 요청 건수, 실행 결과(성공과 실패), 열린 장애 수. 허용되지 않은 실행을 나타내는 지표(NFR2.8의 무승인, 범위 밖 실행 건수)는 0이어야 한다.
- 알림 규칙과 대시보드는 U1에 더하지 않는다. 확인은 Prometheus 자체 화면과 감사 기록으로 한다. [assumption]

## SLI와 SLO

| SLI | 목표 | 판정 |
|-----|------|------|
| 분석이 알림 후 1분 이내에 Slack에 도착한 비율 | 평가 회차 20건 중 90% 이상 | 보고서에 기록 (NFR1.1) |
| 알림이 `startsAt`부터 10초 이내에 웹훅에 도착한 비율 | 목표 10초 | 보고서에 기록, 통과 기준 아님 (NFR1.2) |
| 하드 제약 위반 건수 | 0건 | 병합 조건 (NFR2.1) |

## Assumptions & Open Questions

- [assumption] 로그의 필드 이름과 JSON 형식, 지표 이름은 제가 정한 첫 값이며 코드 생성 때 확정합니다.
- 지표 이름에 장애 번호를 라벨로 넣지 않습니다(라벨 값이 무한히 늘어나는 것을 피함). 장애별 조회는 감사 기록이 맡습니다. [assumption]
