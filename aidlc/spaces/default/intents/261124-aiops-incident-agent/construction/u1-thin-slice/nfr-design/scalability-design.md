# Scalability Design: u1-thin-slice

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/scalability-requirements.md` (NFR6.3, NFR6.6, NFR6.7). 번호는 `NFRx.y`로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/performance-requirements.md`, `reliability-requirements.md`, `observability-requirements.md`, `security-requirements.md`, `tech-stack-decisions.md`
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-spec.md`와 `rules.md` (BR1.5, BR3.6, BR7.7, BR8.3). 규칙은 `BRx.y`로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (C1, C2, C8)
- `nfr-design-questions.md` Q1~Q3
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위

대규모 확장은 목표가 아닙니다. 평가 회차를 한 번에 한 시나리오씩 순서대로 돌리는 1인 환경에서 한도를 넘는 알림이 몰려도 안전하게 받는 것이 목표입니다. 에이전트와 실행 서비스는 단일 replica이며 자동 확장은 두지 않습니다.

## 1. 분석 대기열: 저장소 상태 (NFR6.3)

대기열은 별도 메시지 큐가 아니라 AnalysisRun 표의 `outcome` 열입니다. 대기 순서와 상태가 메모리에 없으므로 에이전트가 재시작되어도 대기 중인 장애가 사라지지 않습니다.

| 단계 | 동작 |
|------|------|
| 요청 만들기 | 장애를 만드는 같은 트랜잭션에서 `pg_advisory_xact_lock`(분석 대기열 전용 키)을 잡고 `outcome = queued`인 행의 수를 센다. 10건 미만이면 AnalysisRun(`queued`, `queuedAt = now()`)을 저장한다. 10건 이상이면 AnalysisRun(`failed`, `queue_full`)을 저장하고 장애를 `분석 중`에서 `분석 실패`로 전환한다 (BR3.6, BR3.7) |
| 시작하기 | 작업자가 `SELECT ... FROM analysis_run WHERE outcome = 'queued' ORDER BY queued_at FOR UPDATE SKIP LOCKED LIMIT n`으로 가져와 `running`으로 바꾼다. `n`은 `3 - 실행 중인 분석 수`이다. 작업자는 2초 주기와 새 요청 이벤트로 깨어난다 |
| 한도 | 동시에 `running`인 분석은 최대 3건(프로세스 안의 세마포어와 DB의 `running` 행 수를 함께 확인) |
| 대기 시간 초과 | 15초마다 도는 점검이 `queuedAt`에서 5분이 지난 `queued` 행을 `failed(queue_timeout)`로 닫고 장애를 `분석 실패`로 바꾼다 |
| 재시작 | 시작할 때 `running`인 채 끊긴 분석은 `failed(agent_restarted)`로, `queued`는 그대로 `queuedAt` 순서로 이어서 시작한다 (BR7.7). 대기 5분을 넘긴 건은 시작 직후 `queue_timeout`으로 닫는다 |

- **열린 장애 6건째부터**: 장애는 만들어 `분석 중`으로 표시하고 분석만 대기열에서 기다린다. 열린 장애 수 자체는 제한하지 않는다(5건은 처리 용량의 기준값이다).
- **상한을 넘을 때**: 대기열이 10건이면 새 장애는 만들어 기록하되 분석 없이 `분석 실패`(사유 `queue_full`)로 바꾸고 스레드에 "직접 대응 필요"를 안내한다. `직접 대응 필요` 라벨은 "분석 완료, 조치 없음"의 뜻이라 쓰지 않는다.
- **용량 한도**: 열린 장애 5건, 분석 동시 3건, 대기 10건, 대기 5분은 설정 파일의 값이며 첫 값이다.

## 2. 열린 장애의 유일성과 동시 알림 (BR1.5)

- `(service_name, alert_rule)`에 대한 부분 유일 색인(`WHERE closed_at IS NULL`)이 열린 장애를 하나로 지킨다. 동시에 같은 알림이 와도 하나는 INSERT에 성공하고 나머지는 유일성 위반을 받아 `alert_ignored_open_incident`로 처리한다(BR1.3).

## 3. 저장소 접근 (NFR6.7)

| 항목 | 설계 |
|------|------|
| 연결 풀 | 에이전트 최대 5, 실행 서비스 최대 3, 재사용 |
| 변경 조회(C8) | 2초 주기. 마지막으로 확인한 버전 이후에 바뀐 열린 장애만 읽는다 (`WHERE closed_at IS NULL AND version > :last_seen`). 시작 직후 첫 조회만 모든 열린 장애를 읽는다. `(closed_at IS NULL, version)`에 부분 색인을 둔다 |
| 감사 기록 조회 | `(incident_id, at)`, `(actor, at)`, `(event, at)`에 색인을 둔다 (NFR8.2) |
| 대기열 조회 | `analysis_run(outcome, queued_at)`에 부분 색인(`WHERE outcome IN ('queued','running')`)을 둔다 |
| 쓰기 경합 | 장애 갱신은 버전 비교(`WHERE version = :expected`)이고 실패하면 다시 읽어 판정한다(최대 3번, BR7.5) |

## 4. 데이터 증가와 디스크 (NFR6.6)

- 장애 한 건은 감사 기록 약 50행 이하와 그 밖의 행 수십 개를 만든다. 평가 회차(20건)와 재주입을 더해도 수천 행이며 PostgreSQL의 경량 설정으로 충분하다. 기록은 평가 기간 동안 지우지 않는다(NFR8.3). 파티셔닝, 보관 정책, 압축은 두지 않는다.
- 서비스 이미지(Python 3.12 slim 계열)가 늘리는 디스크는 U1 설치 뒤 WSL2 가상 디스크 사용량과 호스트 여유(약 10GB 이상 유지)를 U1 확인 기록에 남겨 확인한다.

## 5. 확장하지 않는 것

- 에이전트의 replica를 늘리는 것(이벤트를 프로세스 안에서만 전달하는 C1의 전제), 읽기 복제본, 샤딩, 외부 메시지 큐, 자동 확장은 U1의 범위 밖이다. 평가 회차가 순차라서 필요하지 않다.

## Assumptions & Open Questions

- [assumption] 대기열 점검 주기 15초와 작업자 주기 2초는 제가 정한 첫 값입니다.
- [assumption] 분석 대기열의 키(`pg_advisory_xact_lock`)와 색인 이름은 Code Generation에서 정합니다.
- 열린 장애 5건은 처리 용량의 기준값이며, 6건째부터의 분석은 같은 대기열이 맡습니다.
