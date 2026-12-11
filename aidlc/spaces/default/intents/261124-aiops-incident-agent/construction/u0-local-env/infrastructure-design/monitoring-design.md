# Monitoring Design: U0 로컬 환경과 위험 확인

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/infrastructure-design/infrastructure-specification.md` (배치와 자원 배분)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-design/security-design.md` (알림 경로, 메모리 측정)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/tech-stack-decisions.md` (NFR1.1, NFR6.x)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (계약 C6)
- `infrastructure-design-questions.md` Q2 [Q2]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위

이 문서는 U0 환경 자체를 관측하는 설계입니다. 에이전트가 감시하는 대상 앱의 지표와 알림(장애 시나리오의 알림 규칙)은 U1이 만들며, U0은 알림이 에이전트까지 도달하는 길(지표 저장소, 알림 라우터, 웹훅)과 그 지연을 마련하고 확인합니다. 트레이스는 수집하지 않습니다(FR1.2). 대시보드는 Grafana 없이 Prometheus 화면(port-forward)과 Loki 조회 도구를 씁니다.

## Metrics & KPIs

| Metric | Source | Threshold | Why it matters |
|--------|--------|-----------|----------------|
| VmmemWSL 메모리 | 작업 관리자(Windows), 5초 간격 기록 | 유휴와 시나리오 (a) 주입 중 모두 5GB 이하 | NFR6.1, NFR6.2 환경 통과 기준 |
| Windows 전체 메모리 여유 | 작업 관리자 | 기록만 함, 통과 기준 아님 | 측정 조건 기록 (NFR6.2) |
| WSL2 디스크 사용량과 호스트 남은 여유 | WSL과 Windows | 남은 여유 10GB 이상 | NFR6.4 |
| Pod별 메모리 사용량 | Prometheus (cAdvisor 지표) | 자원 배분 표의 상한 이하 | 어느 구성이 5GB를 넘기는지 찾기 위함 |
| Prometheus 수집 대상 up | Prometheus | 모든 필수 대상이 up | 알림이 만들어지는 전제 |
| 알림 도착 지연 | 수신 Pod 기록과 알림 `startsAt` | 5회 모두 10초 이내 | NFR1.1 |
| PostgreSQL 사용 가능 | Prometheus (PostgreSQL exporter가 없으면 Pod 상태) | Ready | 장애 기록 저장소 가용성 (FR8.3) |
| pg_dump 백업 마지막 성공 시각 | 백업 스크립트 출력 파일의 시각 | 평가 회차 시작 직전과 종료 직후 | NFR8.1 |

## Alerts

| Alert | Condition | Severity | Routes to |
|-------|-----------|----------|-----------|
| 플랫폼 구성 이상 | kube-state-metrics 기준으로 PostgreSQL, Prometheus, Alertmanager, Loki, ArgoCD 중 하나의 Pod가 5분 넘게 Ready가 아님 | 중간 | `null` 수신처(에이전트 웹훅으로 보내지 않음). Alertmanager 화면에서 사람이 확인. `incident` 라벨을 붙이지 않는다 |
| Pod 메모리 합계 경고 | cAdvisor 기준 U0 환경 Pod 메모리 작업 집합의 합이 4.5GB를 넘음(5GB 통과 기준보다 먼저 알림) | 높음 | `null` 수신처. Alertmanager와 Prometheus 화면에서 사람이 확인. 노드 전체와 WSL 오버헤드는 VmmemWSL을 사람이 읽는 것으로 확인 |
| 알림 경로 점검용 테스트 알림 | 수동으로 만든 테스트 알림(`incident="true"`, `serviceName`, `alertRule` 라벨 포함) | 정보 | 수신 Pod (NFR1.1 지연 측정) |

- 장애 시나리오 알림(대상 앱의 오류율 급증 등)은 U1이 규칙으로 만들고 `incident="true"`, `serviceName`, `alertRule` 라벨을 붙여 에이전트 웹훅(C6)으로 보낸다. Alertmanager의 기본 수신처는 `null`이고 `incident="true"` 라벨이 붙은 알림만 에이전트 웹훅으로 가므로, 플랫폼 알림은 라벨이 없어 에이전트의 장애 흐름에 들어가지 않는다. (NFR1.1)
- `incident` 라벨을 쓰는 규칙은 장애 시나리오 알림 규칙뿐이라는 점을 U0의 규칙 검토 항목으로 둔다. [assumption]

## SLIs / SLOs

| SLI | SLO target | Measurement window |
|-----|------------|--------------------|
| 알림 발생(Alertmanager 수신)부터 웹훅 도착까지 지연 | 5회 측정 모두 10초 이내 (NFR1.1) | U0 확인 시 5회 |
| U0 환경 메모리 사용량(VmmemWSL) | 5GB 이하 (NFR6.1) | 유휴(모든 Pod 정상 뒤 10분 안정)와 시나리오 (a) 주입 중 |
| 환경 재생성 | 클러스터를 지우고 `up` 한 명령으로 모든 Pod 정상 (NFR11.1) | U0 확인 시 1회 |
| 백업 복원 | 복원본의 테이블 목록, 행 수, pgvector 동작이 기록과 일치 (NFR8.1) | U0 확인 시 1회 |

SLO를 지속적으로 감시하는 장치는 만들지 않는다. U0은 개발 환경이고 위 값은 확인 때의 합격 기준이다. 서비스 SLO(분석 1분 이내 도착 90%)는 U1 이후가 다룬다. [assumption]

## Logs & Tracing

| 항목 | 설계 |
|------|------|
| 로그 집계 | Loki 한 개와 로그 수집기. 플랫폼 구성의 Pod 로그를 모음. 보관은 1일 [Q2] |
| 로그 조회 | Loki HTTP API 또는 logcli. U0에서 한 번 조회해 확인 (NFR 확인 항목) |
| 로그 내용 | 비밀 값을 로그에 남기지 않는다(NFR7.4). 비밀 값 스크립트는 값을 출력하지 않는다 |
| 지표 보관 | Prometheus 3일 [Q2] |
| 트레이스 | 수집하지 않음 (FR1.2) |
| 대시보드 | 별도 설치 없음. Prometheus 화면(port-forward)을 쓴다 |

## Assumptions & Open Questions

- 노드 메모리 90% 알림과 플랫폼 구성 이상 알림의 구체 기준은 U0 구현에서 확인합니다. [assumption]
- Pod 메모리 지표(cAdvisor)는 kind에서 수집되는지 U0에서 확인합니다. 수집되지 않으면 `kubectl top`으로 대신합니다. [assumption]
