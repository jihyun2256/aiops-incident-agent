# Tech Stack Decisions: u1-thin-slice

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (NFR9, NFR11과 제약). 번호는 `NFR<n>`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-spec.md`와 `rules.md` (구성 요소 배치, BR3.3)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (C1~C8)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/tech-stack-decisions.md` (U0가 고정한 환경과 도구)
- `config/versions.yaml` (고정한 버전), `.github/workflows/ci.yml` (CI의 Python 3.12), `pyproject.toml`
- `nfr-requirements-questions.md` Q1~Q6 [Q5]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 요구사항

| ID | 상위 | 요구사항 | 대상 |
|----|------|----------|------|
| NFR9.1 | NFR9 | LLM 호출은 테스트에서 대체할 수 있어야 한다. LlmGateway를 유일한 호출 경로로 하고 테스트는 같은 인터페이스의 가짜 구현으로 바꾼다. Slack과 쿠버네티스 API와 지표, 로그 저장소도 같은 방식으로 대체할 수 있게 인터페이스 뒤에 둔다. (BR3.1, ADR-005) | U1 |
| NFR9.2 | NFR9 | 승인 확인과 조치 실행 모듈(PermissionChecker, ActionExecutor의 승인 처리와 실행, 상태 전환 검증)의 라인 커버리지는 80% 이상이 병합 조건이다. 전체 커버리지는 PR마다 측정해 표시하며 병합 조건이 아니다. 하드 제약 세 가지의 시나리오는 구현 전에 먼저 쓰고(BDD), 나머지 계층은 구현한 뒤 테스트를 쓴다 (`team.md`의 Testing Posture). | U1 |
| NFR9.3 | NFR9 | 테스트는 `pytest`로 실행하고 린트와 포맷은 `ruff`로 검사한다. CI(GitHub Actions)가 PR에서 둘 다 실행하며 하나라도 실패하면 병합하지 않는다. U1부터 CI의 테스트 대상에 서비스 코드를 더한다. 저장소 수준 제한을 검증하는 테스트(NFR2.5)는 실제 PostgreSQL을 쓴다. [assumption] | U1 |
| NFR11.1 | NFR11 | kind에서 동작하는 구성을 EKS로 같은 방식으로 옮길 수 있게 한다. 서비스는 설정과 비밀 값을 환경 변수나 마운트한 파일로만 받고 호스트 경로에 의존하지 않는다. 컨테이너 이미지는 이미지 태그와 도구 버전을 `config/versions.yaml`의 설정에 고정한다. 장애 기록 저장소는 PostgreSQL 표준 접속만 쓰므로 EKS 시연의 RDS로 바꿔도 코드가 같다. 리전은 us-east-1이다. | U1 (EKS는 U6) |

## 기술 선택

| 영역 | 선택 | 이유 | 대안과 버린 이유 |
|------|------|------|------------------|
| 서비스 언어와 런타임 | Python 3.12, 컨테이너는 `python:3.12-slim` 계열 | 팀 방식(Python, FastAPI). CI가 3.12를 쓰므로 시험한 버전과 배포 버전이 같다 | 개발 PC의 3.14: CI와 다른 버전으로 배포하면 시험한 것과 달라진다 |
| 웹 프레임워크 | FastAPI와 uvicorn (에이전트의 알림 웹훅과 점검, 실행 서비스의 `/executions`) | 팀 방식. 요청 검증과 OpenAPI 문서(계약 C3, C6)를 같은 정의로 쓸 수 있다 | Flask 등: 요청 검증을 따로 붙여야 한다 |
| 데이터 모델 | pydantic v2 | FastAPI와 같은 검증 계층. LLM 출력의 구조 검증(BR3.3)에도 쓴다 | 직접 검증: 규칙이 흩어진다 |
| 저장소 접근 | psycopg 3와 직접 작성한 SQL, 얇은 저장소 계층 | 버전 비교 갱신과 트랜잭션 경계(BR5.10, BR6.5)를 명시적으로 써야 하고 의존을 줄여 메모리를 아낀다 | SQLAlchemy: 추상화가 늘고 상태 전환의 조건부 갱신을 숨긴다 |
| Slack | slack-bolt for Python, Socket Mode | 계약 C7이 Socket Mode를 정했다. 외부 포트가 필요 없다 | HTTP 이벤트 수신: 외부 노출과 서명 검증이 필요하다 |
| LLM | Amazon Bedrock Runtime의 Converse API, 모델 `us.anthropic.claude-haiku-4-5-20251001-v1:0`(us-east-1). 모델은 `config/versions.yaml`에서 바꾼다 | U0가 고정하고 호출 확인을 통과했다. 20초 제한과 비용에 유리하다 [Q5] | 더 큰 모델: 느리고 U1에는 비용 상한이 없다. 정확도 목표를 못 채우면 U5 첫 회차 뒤에 올린다 |
| 쿠버네티스 호출 | 공식 `kubernetes` Python 클라이언트 | 롤백과 이력 조회에 쓰는 표준 방법이다 | kubectl을 서브프로세스로 호출: 출력 해석과 제한 시간 처리가 약하다 |
| 지표와 로그 조회 | `httpx`로 Prometheus HTTP API와 Loki HTTP API 호출 | U0 구성(Prometheus, Loki)을 그대로 쓴다 | 별도 클라이언트 라이브러리: 의존이 늘어난다 |
| 서비스 지표 | `prometheus-client` | 표준 형식으로 `/metrics`를 내보낸다 (Q6) | 직접 형식 작성: 오류가 나기 쉽다 |
| 로그 | 표준 `logging`에 JSON 형식 출력 | 새 의존 없이 NFR 요구(JSON 한 줄)를 맞춘다 | 별도 구조화 로깅 라이브러리: 의존이 늘어난다 |
| 공유 패키지 | `aiops-shared`(Python 패키지)에 데이터 모양, 상태 전환 표와 검증, 이벤트, 저장소 접근을 둔다. 에이전트와 실행 서비스가 같은 코드를 쓴다 | 계약 C1이 정한 대로 한 벌만 둔다 | 서비스마다 복사: 전환 규칙이 갈라진다 |
| 테스트 | pytest, pytest-cov, ruff. 시나리오 테스트는 pytest 함수로 쓰고 이름에 Given, When, Then을 담는다 | 팀 방식(Ruff, pytest). 별도 BDD 도구를 두지 않아 의존이 늘지 않는다 | behave 등: 도구가 늘어난다 |
| 배포 | ArgoCD가 GitHub `main`을 감시(GitOps). 이미지 반입 방식은 아래 열린 질문 | 팀 방식 | - |

## 로컬 환경과 EKS 대응

| 영역 | 로컬(kind) | EKS 시연 |
|------|------------|----------|
| 장애 기록 저장소 | 클러스터 안의 PostgreSQL | RDS(PostgreSQL), 같은 접속 방식 |
| 비밀 값 | `secrets.env`에서 만든 Kubernetes Secret | AWS Secrets Manager (U6) |
| 접근 제한 | ClusterIP와 공유 토큰, 저장소 수준 제한 (NetworkPolicy는 강제 안 됨) | NetworkPolicy 강제 (U6) |
| LLM | Bedrock us-east-1 | 같음 |

## Assumptions & Open Questions

- [assumption] 라이브러리 선택(psycopg 3, pydantic v2, slack-bolt, kubernetes 클라이언트, httpx, prometheus-client)과 `aiops-shared` 패키지 구성은 제가 정한 첫 값입니다. 코드 생성 계획의 승인에서 다시 볼 수 있습니다.
- 이미지를 어디에 올릴지(로컬에서 만들어 `kind load`로 적재하거나 GHCR에 게시)와 태그를 갱신하는 방식은 U0가 U1로 넘긴 항목입니다. U0의 대상 앱은 `kind load`만 썼습니다. 이 결정은 Infrastructure Design과 CI Pipeline에서 정합니다.
- 실제 의존 버전은 코드 생성 때 설정 파일(`pyproject.toml`)에 고정합니다.
