# Reliability Design: u1-thin-slice

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/reliability-requirements.md` (NFR3.1~NFR3.3, NFR8.3). 번호는 `NFRx.y`로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/performance-requirements.md`, `scalability-requirements.md`, `security-requirements.md`, `observability-requirements.md`, `tech-stack-decisions.md`
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-spec.md`와 `rules.md` (BR5.10~BR5.16, BR7.7). 규칙은 `BRx.y`로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (C1 재시작 처리 표, C3, C8)
- `nfr-design-questions.md` Q1~Q3 [Q3]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 1. 확인되지 않으면 실행하지 않는다 (NFR3.1)

| 확인 대상 | 확인 못 할 때 | 동작 |
|-----------|----------------|------|
| 허용 목록 읽기 | 파일을 못 읽거나 비어 있음 | 권한 없음. Decision을 만들지 않고 AuditEntry만 (BR5.1) |
| 저장소 응답(연결 5초, 질의 5초) | 시간 초과, 연결 실패 | 승인 처리에서는 Decision을 만들지 않고 "다시 시도해 주세요"를 본인에게 안내. 실행 서비스에서는 거부(503)하고 실행하지 않음 |
| 장애 상태 재확인 | 읽지 못함 | 실행하지 않음 (BR5.3, BR5.6) |
| 쿠버네티스 API(실행 전) | 10초 안에 응답 없음(조회는 최대 2번 더) | 실행하지 않고 사람에게 알림 (BR5.13). 이미 보낸 patch의 결과를 관찰하지 못하면 failed로 처리 (BR5.12) |
| 실행 서비스 연결 | 연결 불가, 5xx | 같은 Decision ID로 최대 2번 더. 그래도 안 되면 ExecutionRequest와 실제 상태를 확인하고, 알 수 없을 때만 "직접 대응 필요". Decision은 남고 같은 승인자의 재클릭은 같은 Decision으로 이어진다 (BR5.4, BR5.16) |

각 항목에 "실행하지 않는다"를 검증하는 시험을 둔다(허용 목록 읽기 실패, 저장소 무응답, 클러스터 API 무응답).

## 2. 실패 격리 (NFR3.2)

| 실패한 곳 | 영향 범위 | 처리 |
|-----------|-----------|------|
| Slack 호출 | 해당 메시지 표시만 | 다음 상태 변경 때 최신 상태로 맞추고, 메시지 위치가 없으면 새로 올린다 (BR4.6) |
| LLM(시간 초과, 오류, 구조 오류) | 그 장애의 분석만 | `분석 실패` + 사유 코드 (BR3.7) |
| 소스 하나(지표, 로그, 배포 이력) | 해당 소스의 데이터만 | 누락 표시 후 분석 계속 (BR2.2) |
| 한 장애의 처리 오류 | 그 장애만 | 작업자는 장애마다 예외를 잡아 기록하고 다른 장애의 처리를 이어 간다 |
| 실행 서비스 | 승인된 실행만 | 에이전트는 계속 동작하고 승인 안내만 실패로 표시한다 |

- **서킷 브레이커는 두지 않는다.** 알림이 드물고(평가 회차에서 시나리오마다 한 건) 모든 호출에 제한 시간이 있으며 대기열 상한이 있어서, 연속 실패를 감지해 호출을 멈추는 장치의 이득이 작고 상태가 하나 더 늘어난다. 연속 실패는 지표(`aiops_analysis_total{outcome="failed"}`)로 본다. 필요해지면 U2의 비용 상한과 함께 다시 검토한다. [assumption]
- 재시도는 멱등한 호출에만 하고 지터를 넣는다(performance-design.md 3절).

## 3. 점검과 시작 (NFR3.3, NFR8.3) [Q3]

| 점검 | 에이전트 | 실행 서비스 |
|------|----------|--------------|
| `/healthz` (liveness) | 이벤트 루프가 응답하면 통과. 작업자(분석, 변경 조회, 복구 감시)가 5분 넘게 멈추면 실패 | 이벤트 루프가 응답하면 통과 |
| `/readyz` (readiness) | 저장소 연결, 스키마 버전 일치, 설정 로드가 모두 통과해야 준비됨 | 저장소 연결, 스키마 버전 일치, 설정 로드, 허용 목록 읽기가 통과해야 준비됨 |
| 쿠버네티스 API | 준비 판정에 넣지 않는다(잠깐의 API 장애로 Pod가 서비스에서 빠지지 않게). 실행 때 확인한다 | 위와 같음 |

- **시작 점검**: 시작할 때 `aiops.schema_version`을 읽어 코드가 기대하는 버전과 다르면 시작하지 않고 사유를 로그에 남긴 채 종료한다(exit code 2). `db-migrate`를 실행하기 전까지 재시작을 반복한다 (Q3).
- **시작 시간 목표**: 재시작 뒤 60초 안에 준비 상태가 되도록 `readinessProbe`의 시작 지연을 10초, 주기 5초로 둔다. [assumption]
- **종료**: `SIGTERM`을 받으면 새 요청 접수를 멈추고 진행 중인 요청을 최대 20초 기다린 뒤 종료한다(`terminationGracePeriodSeconds: 30`). 실행 서비스는 진행 중인 실행을 끝내거나, 끝내지 못하면 ExecutionRequest.progress가 "전송"인 채 남는다(U3가 확정).

## 4. 재시작과 내구성 (NFR8.3)

| 상황 | 결과 |
|------|------|
| 에이전트가 분석 도중 재시작 | `running`인 분석은 `분석 실패`(agent_restarted). `queued`는 그대로 이어서 시작 (BR7.7) |
| 에이전트가 [승인 대기]에서 재시작 | 상태와 Decision은 저장소에 있다. 15분과 30분 타이머는 U3가 만든다. 승인은 계속 받을 수 있다 |
| 에이전트가 복구 감시 중 재시작 | 열린 감시는 이어지지 않는다(U4). 장애는 `실행 중`으로 남고 스크립트로 닫는다 |
| 실행 서비스가 실행 중 재시작 | progress가 "대기" 또는 "전송"인 요청의 확정은 U3가 만든다. 장애는 `실행 중`으로 남는다 |
| 알림 발생원이 에이전트에 보낼 때 에이전트가 내려가 있음 | Alertmanager가 알림을 다시 보낸다(재전송). 그 사이에 시간이 지나 지연으로 기록된다 |
| PostgreSQL 재시작 | 서비스는 연결을 다시 만든다. 저장소가 응답하지 않는 동안은 1절의 확인 불가 동작 |

- 승인 처리와 상태 전환은 트랜잭션이고(BR5.10), 중간에 끊겨도 반쪽 기록이 남지 않는다. Decision은 승인 시점에 저장되어 실행 서비스가 다시 읽으므로 에이전트가 응답을 못 받고 죽어도 같은 Decision ID로 이어진다.
- 백업은 U0의 `scripts/backup-db`를 평가 회차 시작 직전과 종료 직후 사람이 호스트에서 실행한다(U0 NFR8.1).

## 5. 롤백 실행 절차와 관찰 (BR5.11, BR5.12)

1. 대상 Deployment와 그 ReplicaSet 이력을 조회한다. 대상 템플릿 식별자(`pod-template-hash`)를 가진 ReplicaSet이 이력에 있고 현재 리비전이 아닌지 확인한다(없으면 OUT_OF_WHITELIST로 거부).
2. 현재 템플릿 식별자가 이미 대상과 같으면 다시 적용하지 않는다(멱등).
3. 대상 ReplicaSet의 파드 템플릿을 Deployment의 `spec.template`에 `patch`한다.
4. 관찰: Deployment의 `observedGeneration`이 `generation`과 같아지고 새 현재 ReplicaSet의 템플릿 식별자를 읽을 수 있을 때까지 2초 간격으로 최대 60초 조회한다. 그 식별자가 대상과 같으면 `succeeded`이다. 60초 안에 확인하지 못하거나 다르면 `failed`이다.
5. 성공은 템플릿이 적용된 것이며 파드가 Ready가 되었는지는 판정하지 않는다. 그것은 복구 감시가 판정한다(BR6.3). 60초는 첫 값이다. [assumption]

## 5-1. 시각의 기준 (BR7.3)

- 전환과 기록의 시각(`pendingSince`, `completedAt`, `closedAt`, `openedAt`, `at`)은 DB의 `now()`(UTC)를 쓴다. 에이전트와 실행 서비스의 시계가 어긋나도 한 시계로 정해진다. 웹훅 수신 시각(`receivedAt`)만 프로세스 시계를 쓰고(BR1.1), 지표 시각은 지표 저장소의 값을 그대로 쓴다. 기간은 UTC 값끼리 빼서 계산하고 음수가 나오면 이상값으로 기록한다.

## 6. 실패 시나리오 표 (구현 전에 먼저 쓴다)

| 상황 | 기대 동작 |
|------|-----------|
| 허용 목록을 읽을 수 없다 | 승인이 거부되고 실행되지 않는다 |
| 저장소가 5초 안에 응답하지 않는다 | 승인 처리와 실행이 모두 일어나지 않는다. 장애 상태는 바뀌지 않는다 |
| 클러스터 API가 응답하지 않는다 | 실행 전이면 실행하지 않고, 이미 보낸 뒤이면 관찰한 실제 상태로 판정한다 |
| 에이전트가 Decision 저장 직후 죽는다 | 같은 승인자의 다음 클릭이 같은 Decision으로 이어진다 |
| 대기열이 가득 찼을 때 새 알림이 온다 | 장애가 만들어지고 `분석 실패`(queue_full)로 바뀐다 |
| 분석이 queued인 채 에이전트가 재시작한다 | 대기 요청이 사라지지 않고 순서대로 시작된다 |
| 스키마 버전이 맞지 않는다 | 서비스가 시작하지 않는다 |

## Assumptions & Open Questions

- [assumption] 서킷 브레이커를 두지 않는 결정, 관찰 최대 60초, 종료 유예 30초, 준비 점검 값은 제가 정한 첫 값입니다.
- 실행 서비스가 재시작될 때 progress가 남은 ExecutionRequest의 확정, 에이전트 재시작 뒤 이어서 처리하기는 U3와 U4가 만듭니다.
