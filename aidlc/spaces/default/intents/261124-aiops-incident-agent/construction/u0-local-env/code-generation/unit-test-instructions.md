# Unit Test Instructions: U0 로컬 환경과 위험 확인

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/code-generation/code-generation-plan.md` (계획과 테스트 표)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-design/security-design.md` (CI와 검증 설계)
- `aidlc/spaces/default/memory/team.md`의 Testing Posture (팀 방식 요약은 계획에 있음)

## 테스트 프레임워크 설정

- 언어와 도구: Python, pytest, pytest-cov, Ruff(린트와 포맷), PyYAML. 설정은 `pyproject.toml`에 둔다(계획 Step 4, Step 5).
- 가상 환경(프로젝트 루트에서 한 번): `py -m venv .venv` (Windows의 `py` 런처를 쓴다. `python` 명령이 Windows Store 별칭을 가리킬 수 있어 쓰지 않는다. `.venv/`는 `.gitignore`에 포함되어 있다)
- 설치: `.venv\Scripts\python.exe -m pip install -e ".[dev]"`
- 테스트 대상 경로: `tests/u0`. 커버리지 대상: `tools/aiops_env`.

## 이 Unit의 테스트 실행 명령

```
.venv\Scripts\python.exe -m pytest tests/u0 -q
```

- 이 명령은 U0의 테스트만 실행한다(프로젝트 전체가 아님). 실행기와 설정은 계획 Step 5에서 첫 테스트보다 먼저 만든다.
- 커버리지를 같이 보려면: `.venv\Scripts\python.exe -m pytest tests/u0 -q --cov=tools/aiops_env --cov-report=term-missing`. 이 명령의 종료 코드가 커버리지 하한 때문에만 실패하면 테스트 실패가 아니며, 하한 판단은 Build and Test가 전체 스위트로 한다.
- 린트: `.venv\Scripts\python.exe -m ruff check tools tests` (PR CI와 같은 검사. CI는 리눅스 러너에서 `python -m ...`로 실행한다)
- WSL에서 실행할 때는 WSL 안에서 따로 만든 가상 환경(`python3 -m venv .venv-wsl` 등)을 쓴다. Windows용 `.venv`와 섞지 않는다.

## 기대 커버리지

- `tools/aiops_env`의 라인 커버리지 80% 이상을 목표로 한다. 팀 규칙은 승인 확인과 조치 실행 모듈에만 하한을 걸고 전체 하한은 두지 않으므로 이 값은 표시 목표이다. 전체 스위트에서의 하한 확인은 Build and Test가 한다.

## 테스트 구성

| 파일 | 내용 | 개수 |
|------|------|------|
| `tests/u0/test_versions.py` | `versions.yaml` 검증과 매니페스트 버전 일치 | 3 |
| `tests/u0/test_secret_refs.py` | 서비스 Pod의 Secret 참조 점검 | 3 |
| `tests/u0/test_routing.py` | Alertmanager 라우팅 검사 | 2 |
| `tests/u0/test_repo_manifests.py` | 실제 `deploy/`, `config/` 전체 검사 | 1 |
| `tests/u0/test_scripts.py` | 스크립트 줄바꿈 LF와 `secrets-apply`의 경로 거부 | 1 |

합계 약 10개. 하드 제약 시나리오 테스트(무승인 실행 0건, 범위 밖 실행 0건, 승인과 실행 일치율 100%)는 이 Unit에 대상 코드가 없어 없다. U1과 U3에서 구현 전에 먼저 쓴다.

## 모킹과 스텁

- 실제 클러스터, Bedrock, GitHub를 부르지 않는다. 테스트는 저장소의 파일만 읽는다.
- `secrets-apply`의 경로 거부 테스트는 임시 폴더에 가짜 값 파일을 만들고 스크립트의 인자 검사 단계까지만 실행한다. `kubectl`은 실행하지 않는다(PATH에 없는 가짜 이름으로 호출이 일어나지 않게 함).
- LLM 호출은 이 Unit에 없다.

## 테스트 데이터 관리

- 테스트용 YAML(잘못된 `versions.yaml`, 잘못된 매니페스트, 잘못된 Alertmanager 설정)은 `tests/u0/data/`에 둔다.
- 비밀 값처럼 보이는 가짜 값은 만들지 않는다. 필요하면 명백한 가짜 이름(`example`, `placeholder`)만 쓴다. 공개 저장소이므로 실제 비밀 값은 테스트 데이터에도 넣지 않는다.

## 사람이 실행하는 확인 절차

실제 클러스터를 올려 확인하는 항목(메모리 실측, 환경 재생성, 백업과 복원, Bedrock 호출, 알림 지연 5회, `kubectl auth can-i`, push protection, 브랜치 보호, 첫 PR의 CI 통과)은 자동 테스트가 아니라 `docs/u0-verification.md`의 절차와 기록표로 사람이 실행한다.
