# Security Requirements: u1-thin-slice

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (NFR2, NFR7). 번호는 `NFR<n>`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-spec.md`와 `rules.md` (BR5.1~BR5.16, BR3.1, BR8.2). 규칙은 `BRx.y`로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (C3 실행 요청, C6 알림 웹훅, C7 Slack)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/security-requirements.md` (U0가 U1로 넘긴 NFR2.1, NFR2.2, NFR2.3, NFR7.6과 알려진 한계)
- `nfr-requirements-questions.md` Q1~Q6 [Q1] [Q2] [Q3] [Q4] [Q5] [Q6]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위

U1이 만드는 에이전트 프로세스와 실행 서비스의 보안 요구입니다. 요구사항 ID는 인셉션 NFR ID에 소번호를 붙입니다. 하드 제약 세 가지(무승인 실행 0건, 범위 밖 실행 0건, 승인과 실행 일치율 100%)는 기능 설계의 규칙이 지키고, 여기서는 그 규칙이 깨지지 않게 하는 접근 통제, 비밀 값 처리, 저장소 권한을 정합니다. 방식을 고르는 일(트리거, 역할 권한, Secret 마운트의 구체)은 NFR Design이 합니다.

## 요구사항

| ID | 상위 | 요구사항 | 대상 |
|----|------|----------|------|
| NFR2.1 | NFR2 | 하드 제약 세 가지를 검증하는 시나리오 테스트를 구현 전에 먼저 쓰고, 통과를 병합 조건으로 한다. 시나리오는 기능 설계의 "먼저 쓰는 시나리오" 표를 따른다. 승인 확인과 조치 실행 모듈(PermissionChecker, ActionExecutor의 승인 처리와 실행, 상태 전환 검증)의 라인 커버리지는 80% 이상이다. | U1 |
| NFR2.2 | NFR2 | 승인자 확인은 이중이다. 에이전트는 Decision을 저장하기 전에 허용 목록을 확인하고(허용되지 않은 클릭은 Decision 없이 AuditEntry만, BR5.1, BR5.4), 실행 서비스는 저장소의 Decision과 승인자 권한을 다시 확인한다(BR5.6). 목록을 읽지 못하면 권한 없음이다. | U1 |
| NFR2.3 | NFR2 | 실행 서비스 요청(C3)과 알림 웹훅(C6)은 각각 별도의 공유 토큰을 `Authorization: Bearer` 헤더로 확인한다. 토큰은 32바이트 이상의 무작위 값이고 비교는 상수 시간 비교로 한다. 토큰이 없거나 틀리면 401로 답하고 AuditEntry(request_unauthorized)를 남기며 요청 본문으로 어떤 처리도 하지 않는다. 교체는 수동이다(새 값을 `secrets.env`에 넣고 Secret을 다시 만든 뒤 해당 Pod를 다시 시작). 웹훅 토큰은 Alertmanager가 파일로 읽는다. [Q3] [assumption: 상수 시간 비교] | U1 |
| NFR2.4 | NFR2 | 실행 권한과 분석 권한을 저장소에서도 나눈다. 저장소 계정은 셋이다. 에이전트 계정은 Decision을 쓰고 ExecutionRequest와 ExecutionResult를 쓰지 못한다. 실행 서비스 계정은 Decision을 읽기만 한다. 평가 도구 계정은 조회 전용 뷰만 읽는다(C4). 장애 상태 전환 [승인 대기]에서 [실행 중], [실행 중]에서 [실행 실패], 실행 성공 기록(version만 올림, T6a)은 실행 서비스 계정만 쓸 수 있고, closeReason의 manual_reset은 관리용 계정만 쓸 수 있다. 이 제한은 코드 경로뿐 아니라 저장소 쪽에서도 강제한다. 어떤 방식(트리거, 역할 권한 등)으로 막을지는 NFR Design에서 정한다. [Q4] | U1 |
| NFR2.5 | NFR2 | 위 제한의 검증 테스트를 둔다. 에이전트 계정으로 [승인 대기]에서 [실행 중]으로의 전환(T5)을 직접 시도하면 실패하고, [실행 중]에서 [실행 실패]로의 전환(T6)과 실행 성공 기록(T6a, version만 올림)을 직접 시도해도 실패하며, 에이전트 계정으로 ExecutionRequest나 ExecutionResult를 쓰면 실패하며, 실행 서비스 계정으로 Decision을 쓰면 실패하고, 에이전트와 실행 서비스 계정으로 closeReason을 manual_reset으로 쓰면 실패한다. 이 테스트는 하드 제약 시나리오 테스트에 포함되어 병합 조건이다. [Q4] | U1 |
| NFR2.6 | NFR2 | 쿠버네티스 권한도 나눈다. 에이전트의 ServiceAccount는 대상 네임스페이스의 Deployment, ReplicaSet, Pod를 조회하기만 한다. 실행 서비스의 ServiceAccount는 대상 네임스페이스의 Deployment를 롤백하는 데 필요한 최소 권한(Deployment 조회와 수정, ReplicaSet 조회)만 가진다. U0의 sa-agent와 sa-executor를 따른다. | U1 |
| NFR2.7 | NFR2 | 승인자 허용 목록(Slack 사용자 ID)은 설정 한 곳이 단일 출처이고(ADR-010), 값은 저장소에 커밋하지 않고 `secrets.env`에서 만든 설정으로 주입한다. 목록을 바꿔도 이미 저장된 Decision은 바뀌지 않으며, 실행 서비스는 실행 직전에 현재 목록으로 다시 확인한다. [assumption] | U1 |
| NFR7.1 | NFR7 | 비밀 값(Slack 봇 토큰과 앱 토큰, Bedrock 자격 증명, DB 비밀번호, 공유 토큰 둘)은 코드, 저장소, 컨테이너 이미지, 로그, 감사 기록, Slack 메시지에 넣지 않는다. 값은 `~/.aiops/secrets.env`에서 읽어 Kubernetes Secret으로만 만들고, 저장소에는 값이 빠진 키 이름 템플릿(`secrets.env.example`)만 둔다. 공유 토큰도 같다. [Q3] | U1 |
| NFR7.2 | NFR7 | 서비스 Pod와 Alertmanager는 자기에게 필요한 Secret과 설정만 참조한다. 참조는 아래 표를 따른다. 관리용 DB 계정(NFR2.4)의 자격 증명은 어떤 Pod에도 넣지 않는다. Pod 명세의 참조는 `scripts/check-secret-refs`가 아래 표와 맞는지 검사한다(U0 기존 도구 확장). | U1 |
| NFR7.3 | NFR7 | LLM으로 보내는 모든 데이터는 마스킹을 거친다(BR3.1). 이메일, 카드번호 형태, 토큰과 키 형태를 마스킹하는 테스트를 두고, 마스킹을 확인하지 못하면 보내지 않는 테스트를 둔다. | U1 |
| NFR7.4 | NFR7 | Slack은 Socket Mode로 에이전트가 먼저 연결한다. 외부로 열리는 포트를 만들지 않는다. 알림 웹훅과 실행 서비스는 ClusterIP로만 노출한다. | U1 |
| NFR7.5 | NFR7 | 서비스 컨테이너는 root가 아닌 사용자로 실행하고 이미지에 비밀 값을 넣지 않는다. [assumption] | U1 |

## 서비스별 Secret과 설정 참조 (NFR7.2)

| 대상 | 참조하는 것 | 참조하지 않는 것 |
|------|-------------|------------------|
| 에이전트 Pod | 에이전트 DB 계정, 알림 웹훅 토큰(들어오는 알림 확인용), 실행 토큰(실행 서비스를 호출할 때 보내는 값), Slack 봇 토큰과 앱 토큰, Bedrock 자격 증명, 승인자 허용 목록 설정 | 관리용 DB 계정, 실행 서비스 DB 계정 |
| 실행 서비스 Pod | 실행 서비스 DB 계정, 실행 토큰(들어오는 요청 확인용), 승인자 허용 목록 설정(PermissionChecker, 에이전트와 같은 값) | 관리용 DB 계정, 에이전트 DB 계정, 웹훅 토큰, Slack과 Bedrock 자격 증명 |
| Alertmanager Pod | 알림 웹훅 토큰(보내는 값, 파일로 마운트) | 모든 DB 계정, 실행 토큰, Slack과 Bedrock 자격 증명 |
| 평가 도구(U5) | 평가 도구 DB 계정(조회 전용 뷰만) | 그 밖의 모두 |

토큰과 비밀 값은 `secrets.env`에서 읽어 Secret으로만 만들고 저장소와 이미지, 로그에는 넣지 않는다(NFR7.1). 허용 목록 설정은 비밀 값은 아니지만 사용자 ID라서 저장소에 커밋하지 않고 `secrets.env`에서 만든 설정으로 주입한다(NFR2.7).

## 알려진 한계

- **로컬에서 NetworkPolicy가 강제되지 않는다**: U0의 알려진 한계가 U1에도 그대로 적용됩니다. 같은 클러스터의 다른 Pod가 서비스에 네트워크로 닿을 수 있어서, 이번에는 NFR2.3의 토큰(실행 서비스와 알림 웹훅)과 NFR2.4의 저장소 수준 제한과 NFR7.2의 Secret 분리로 보완합니다. 에이전트나 실행 서비스의 자격 증명이 유출되면 보완이 무력해지는 위험은 1인 로컬 환경에서 받아들입니다.
- **U1에는 건당 비용 상한이 없다**: 비용 상한(0.5달러)은 U2가 만듭니다. 그동안 가짜 알림이 LLM 비용을 쓰게 할 위험은 알림 웹훅의 토큰(NFR2.3)과 같은 장애의 중복 분석 방지(BR1.3)로 줄입니다.
- **공유 토큰의 범위**: 토큰은 호출자가 허용된 서비스인지 확인하는 용도이며 승인 권한을 대신하지 않습니다. 승인 권한은 Decision과 허용 목록으로만 정해집니다.

## Assumptions & Open Questions

- [assumption] 토큰 비교 방식(상수 시간)과 컨테이너 비root 실행(NFR7.5)은 제가 정한 첫 값입니다.
- 한 줄 요약 게시 API(C5)의 인증은 U3 설계에서 정합니다. U1은 C5를 제공하지 않습니다.
- 저장소 수준 강제의 구체 방식, 계정과 역할 이름, Secret 마운트 방식은 NFR Design에서 정합니다. [Q4]
- 이미지를 어디에 올릴지(로컬 `kind load` 또는 GHCR)와 태그를 갱신하는 방식은 U0가 U1로 넘긴 항목이며 Infrastructure Design과 CI Pipeline에서 정합니다. 이 결정은 이 문서의 요구사항을 바꾸지 않습니다.
