# Scalability Requirements: u1-thin-slice

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (NFR6, NFR8). 번호는 `NFR<n>`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-spec.md`와 `rules.md` (BR1.5, BR3.6, BR7.4, BR8.3)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (C2 저장소, C8 조회)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/tech-stack-decisions.md` (NFR6.4, NFR8.1)
- `nfr-requirements-questions.md` Q1~Q6 [Q1] [Q6]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위

이 프로젝트는 1인 평가용이라 대규모 확장은 목표가 아닙니다. 평가 회차(시나리오마다 5회, 총 20건)를 한 번에 하나씩 순서대로 돌리는 부하가 기준입니다. 아래 값은 그 부하를 안전하게 받는 한도입니다.

## 요구사항

| ID | 상위 | 요구사항 | 대상 |
|----|------|----------|------|
| NFR6.3 | NFR6 | 분석은 동시에 최대 3건까지 실행하고, 그 이상은 메모리가 아니라 저장소(AnalysisRun의 queued 상태, BR3.6)에서 기다린다. 대기 순서는 queuedAt이고, 에이전트가 재시작되어도 대기 중인 요청은 사라지지 않고 queuedAt 순서로 이어서 시작한다(BR7.7). 열린 장애가 6건째 이상이 되어도 장애는 만들어 [분석 중]으로 표시하고 분석은 같은 대기열에서 기다린다. 대기열 상한은 queued 10건이며 상한을 넘는 새 장애는 장애를 만들어 기록하되 분석 없이 [분석 실패](사유 queue_full)로 바꾸고 스레드에 "직접 대응 필요"를 안내한다. queued로 5분을 넘게 기다린 요청은 [분석 실패](queue_timeout)로 바꾼다. 같은 (serviceName, alertRule)의 열린 장애는 하나뿐이다(BR1.5). 에이전트와 실행 서비스는 각각 replica 1개로 돌리고, 평가 회차는 한 번에 한 시나리오만 주입한다. 열린 장애 5건, 분석 동시 3건, 대기 10건, 대기 5분은 첫 값이다. [assumption] | U1 |
| NFR6.6 | NFR6 | 장애 한 건이 만드는 저장소 행은 감사 기록 약 50행 이하(알림 수신, 전환, 결정, 실행, 복구)이고, 한 평가 회차(20건)와 재주입을 더해 수천 행 안이다. 이 규모는 PostgreSQL의 경량 설정으로 충분하며 기록은 평가 기간 동안 지우지 않는다(NFR8.3). 서비스 이미지가 늘리는 디스크는 U0의 디스크 여유 기록(호스트 여유 약 10GB 이상 유지, U0 NFR6.4의 기준)을 깨지 않아야 하며 U1 설치 뒤 다시 기록한다. [assumption] | U1 |
| NFR6.7 | NFR6 | 저장소 연결은 에이전트 최대 5개, 실행 서비스 최대 3개로 제한하고 연결을 재사용한다. 에이전트의 저장소 변경 조회(2초 주기, BR8.3)는 마지막으로 확인한 버전 이후에 바뀐 열린 장애만 읽는다. 시작 직후 첫 조회만 모든 열린 장애를 읽는다. [assumption] | U1 |

## Assumptions & Open Questions

- [assumption] 동시에 열린 장애 5건, 분석 동시 3건, 대기열 상한 10건, 대기 5분, 연결 수 5와 3은 제가 정한 첫 값입니다. 평가 회차가 순차라서 이 한도에 닿을 일은 드뭅니다. 열린 장애 5건은 처리 용량의 기준이며, 열린 장애 수 자체를 제한하지는 않습니다(6건째부터는 분석이 대기열에서 기다림).
- U1의 NFR6.6, NFR6.7은 검토에서 U0의 NFR6.4, NFR6.5와 번호가 겹친다는 지적을 받아 새 번호로 바꾼 것입니다. U0의 NFR6.5(U1 전체 메모리 측정)는 이 단계에서 NFR6.1이 됩니다.
- 에이전트를 여러 replica로 늘리는 것은 U1 범위 밖입니다. 단일 replica를 전제로 이벤트를 프로세스 안에서만 전달합니다(C1).
