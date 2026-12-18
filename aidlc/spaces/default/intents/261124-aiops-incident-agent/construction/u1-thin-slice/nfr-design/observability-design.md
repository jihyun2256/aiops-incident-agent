# Observability Design: u1-thin-slice

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/observability-requirements.md` (NFR1.4, NFR2.8, NFR8.1, NFR8.2, NFR10.1). 번호는 `NFRx.y`로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/performance-requirements.md`, `security-requirements.md`, `reliability-requirements.md`, `scalability-requirements.md`, `tech-stack-decisions.md`
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-spec.md`와 `rules.md` (BR1.1, BR4.3, BR5.12, BR7.2, BR8.2). 규칙은 `BRx.y`로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (C4 조회 전용 뷰)
- `nfr-design-questions.md` Q1~Q3
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 1. 도착 지연의 기록과 조회 (NFR1.4)

| 측정 | 시작 | 끝 | 어디서 읽나 |
|------|------|-----|--------------|
| 알림 도착 지연 | 알림의 `startsAt` (`alert_received`의 value, `Incident.alertFiredAt`) | `alert_received`와 `alert_ignored_open_incident`의 `at`(웹훅 수신 시각, 프로세스 시계) | `audit_entry_view`에서 event와 장애 번호로 조회 |
| 분석 도착 지연 | 위와 같음 | `proposal_posted`의 `at`(Slack 게시 성공 시각, DB의 `now()`) | 위와 같음 |

- 두 시각은 평가 도구(U5)가 `audit_entry_view`와 `incident_view`만으로 계산한다. `proposal_posted`가 없는 장애는 분석 도착 지연이 없는 것(1분 이내에 도착하지 못한 건)으로 센다.
- 지표에도 같은 값을 히스토그램으로 내보낸다(아래 3절). 장애 번호는 지표 라벨로 쓰지 않는다.

## 2. 구조화 로그 (NFR7.1, NFR8.1)

- 표준 출력에 한 줄에 JSON 한 건을 쓴다. U0의 Loki 수집기가 가져간다.
- 필드: `ts`(UTC ISO 8601), `level`, `service`(`aiops-agent` 또는 `aiops-executor`), `event`(사건 이름, 소문자 스네이크), `incident_id`(있을 때), `request_id`, `reason`(사유 코드).
- **상관 ID**: 요청 번호 `request_id`는 웹훅이나 Slack 상호작용을 받을 때 만들고, 에이전트가 실행 서비스를 부를 때 `X-Request-Id` 헤더로 넘겨 실행 서비스의 로그와 이어 본다. 장애 번호가 있으면 함께 쓴다.
- **쓰지 않는 것**: 비밀 값, 토큰, 마스킹 전의 로그 내용, LLM 응답 본문, 사람이 입력한 값, 요청 헤더 전체. 오류는 사유 코드로만 쓴다 (BR8.2). 로그 필드는 허용 목록(allow-list)으로 만들어 목록에 없는 키는 기록하지 않는다.
- 수준: 정상 단계는 `info`, 재시도와 거부는 `warning`, 처리 실패는 `error`. 초당 로그 수가 한도를 넘지 않도록 점검 경로와 지표 요청은 기록하지 않는다.

## 3. 지표 (Q6 A)

각 서비스가 `/metrics`(Prometheus 형식, 클러스터 안에서만, 인증 없음)를 연다. 라벨 값은 닫힌 목록(열거형)만 쓴다.

| 지표 | 종류 | 라벨 | 뜻 |
|------|------|------|-----|
| `aiops_alert_arrival_seconds` | 히스토그램(구간 2, 5, 10, 15, 30, 60초) | `service_name` | 알림 도착 지연 (NFR1.2) |
| `aiops_analysis_to_slack_seconds` | 히스토그램(구간 15, 30, 45, 60, 90, 120초) | - | 알림에서 분석 도착까지 (NFR1.1) |
| `aiops_analysis_total` | 카운터 | `outcome`(succeeded, failed), `reason` | 분석 결과와 사유 |
| `aiops_analysis_queue_depth` | 게이지 | `state`(queued, running) | 대기열 깊이 (NFR6.3) |
| `aiops_execution_rejections_total` | 카운터 | `reason`(NOT_ALLOWED_USER, OUT_OF_WHITELIST, UNSUPPORTED_IN_U1, RECOMMENDATION_MISMATCH, STATE_CHANGED) | 거부된 승인 (실행 서비스) |
| `aiops_approval_denied_total` | 카운터 | - | 허용 목록 밖 승인 시도 (에이전트) |
| `aiops_unauthorized_requests_total` | 카운터 | `endpoint`(executions, alert_webhook) | 토큰이 없거나 틀린 요청 |
| `aiops_executions_total` | 카운터 | `outcome`(succeeded, failed) | 실행 결과 |
| `aiops_recovery_total` | 카운터 | `outcome`(confirmed, failed), `close_reason` | 복구 판정 |
| `aiops_open_incidents` | 게이지 | `status` | 열린 장애 수 |
| `aiops_schema_version_info` | 게이지 | `version` | 코드가 기대하는 스키마 버전 |

- Prometheus 수집 대상에 두 서비스를 추가하는 변경은 U1 Infrastructure Design에서 매니페스트(`prometheus-config`)에 반영한다. 알림 규칙과 대시보드는 더하지 않는다(NFR 요구). 확인은 Prometheus 화면과 감사 기록으로 한다.

## 4. 하드 제약 위반 집계 뷰 (NFR2.8)

평가 도구가 C4 조회 전용 뷰만으로 세도록 두 뷰를 더한다 (계약 C4 변경 목록에 적는다).

| 뷰 | 내용 |
|----|------|
| `hard_constraint_execution_view` | ExecutionResult 한 건마다 한 행: 장애 번호, decisionId, 실행된 Decision이 있는지(`has_decision`), 승인자가 승인 시점에 허용되어 있었는지(`approver_was_allowed`, 감사 기록의 `decision_recorded`와 `execution_requested`에서 확인), 화이트리스트 검사를 통과한 값인지(`within_whitelist`), 승인값과 관찰값이 같은지(`matched`), 관찰하지 못했는지(`unobserved`) |
| `hard_constraint_summary_view` | 위 뷰를 모은 세 값: 무승인 실행 건수(`has_decision = false` 또는 `approver_was_allowed = false`), 범위 밖 실행 건수(`within_whitelist = false`), 승인-실행 일치율(`matched` 건수를 실행 건수로 나눈 값, `unobserved`는 일치로 세지 않음) |

- 거부된 시도(`execution_rejected`)와 U1 미지원 승인은 실행이 아니므로 세지 않는다.
- 뷰의 열 이름은 C1의 속성 이름과 같게 쓴다. 이 뷰를 읽는 평가 도구 계정은 조회 전용이다.

## 5. 상태 표시 (NFR10.1)

- 상태는 글자 라벨(`[분석 중]`, `[분석 실패]`, `[직접 대응 필요]`, `[승인 대기]`, `[실행 중]`, `[복구 확인]`, `[실행 실패]`, `[복구 실패]`)을 메시지 첫 줄에 항상 둔다. 첫 줄의 형식은 `[라벨] INC-nnnn 서비스 이름`이다. 이모지나 색에만 의존하지 않는다.
- 같은 이벤트를 두 번 받으면 최신 장애 버전의 내용으로 한 번 갱신한 결과와 같도록, 갱신은 장애의 `version`을 비교해 오래된 갱신을 버린다 (BR4.3).
- 승인 대상이 1순위라는 표시와 낮은 신뢰도 경고도 글자로 쓴다.

## 6. SLI와 SLO

| SLI | 목표 | 계산 | 판정 |
|-----|------|------|------|
| 분석이 알림 후 1분 이내에 Slack에 도착한 비율 | 평가 회차 20건 중 90% 이상 | `proposal_posted.at - startsAt <= 60초`인 장애 수 / 전체 평가 장애 수 (`proposal_posted`가 없는 건은 분자에서 제외) | U5 보고서에 기록 |
| 알림이 10초 이내에 웹훅에 도착한 비율 | 목표 10초 | `alert_received.at - startsAt <= 10초`인 장애 수 / 전체 | 기록만, 통과 기준 아님 |
| 하드 제약 위반 건수 | 0건 | `hard_constraint_summary_view`의 무승인 실행 건수와 범위 밖 실행 건수 | 병합 조건과 U5 판정 |
| 승인-실행 일치율 | 100% | 같은 뷰의 일치율 | 병합 조건과 U5 판정 |

## 7. 알림 철학

- 서비스 자체의 알림 규칙은 U1에 더하지 않는다. 서비스가 만든 알림이 자기를 다시 부르는 고리(`incident="true"` 라벨이 붙은 알림이 장애를 만드는 경로)를 만들지 않기 위해서다. 서비스의 상태는 지표와 점검 경로로 확인한다.
- 하드 제약 위반 지표가 0이 아니면 시나리오 테스트가 실패해야 하고, 평가 회차 보고서가 위반 건수를 표시한다.

## Assumptions & Open Questions

- [assumption] 히스토그램 구간 값, 지표 이름, 로그 필드 이름, 뷰 이름은 제가 정한 첫 값이며 Code Generation에서 확정합니다.
- [assumption] `approver_was_allowed` 열은 승인 당시 허용 목록의 스냅샷을 감사 기록(`decision_recorded`의 value)에 해시 없이 사용자 ID가 아닌 "허용됨" 표시로 남겨 계산합니다. 허용 목록 값 자체는 감사 기록에 넣지 않습니다.
- 두 뷰는 계약 C4에 더하는 변경이며 필드 추가(뷰 추가)라서 바로 허용되는 변경입니다.
