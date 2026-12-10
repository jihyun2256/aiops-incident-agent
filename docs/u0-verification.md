# U0 확인 절차와 결과 기록

사람이 직접 실행하는 절차입니다. 이 단계에서는 클러스터를 만들거나 AWS를 호출하지 않았으므로 아래 표는 모두 비어 있습니다. 결과는 실행한 사람이 채웁니다.

**먼저 할 일**: `config/versions.yaml`의 버전은 온라인 확인 없이 정했습니다. 아래 0번에서 각 버전이 실제로 존재하고 서로 호환되는지 확인하고, 바꿨다면 `deploy/`의 이미지 태그와 `deploy/argocd/apps/chaos-mesh.yaml`의 차트 버전도 같은 값으로 고친 뒤 `.venv\Scripts\python.exe -m pytest tests/u0 -q`(가상 환경은 `docs/u0-environment.md`의 "Python 가상 환경" 참고)가 통과하는지 봅니다.

## 알려진 한계 (확인 전에 읽기)

- 로컬 kind에서는 NetworkPolicy가 강제되지 않습니다. 토큰, 계정과 Secret 분리, Decision 재확인으로 보완합니다. EKS에서는 강제합니다.
- Secret 마운트는 Pod 명세가 정하며 ServiceAccount의 RBAC가 아닙니다. 통제의 신뢰 기반은 ArgoCD 권한, `main` 병합, PR 검토, `check-secret-refs`입니다.
- 알림 웹훅(계약 C6)에는 호출자 인증이 없습니다. 인증은 U1과 U3 설계에서 정합니다.

## 0. 도구 버전 확인 (NFR11.1)

| 도구 | versions.yaml 값 | 존재 확인 | 호환 확인 | 바꾼 값 |
|------|------------------|-----------|-----------|---------|
| kind / Kubernetes 노드 이미지 | v0.25.0 / v1.31.2 | | | |
| PostgreSQL pgvector 이미지 | 0.8.0-pg16 | | | |
| ArgoCD (core-install) | v2.13.2 | | | |
| Chaos Mesh 차트 | 2.7.0 | | | |
| Prometheus / Alertmanager | v3.0.1 / v0.27.0 | | | |
| kube-state-metrics | v2.14.0 | | | |
| Loki / Promtail | 3.3.2 / 3.3.2 | | | |
| Bedrock 모델 ID (`check-bedrock` 기본값) | us.anthropic.claude-3-5-haiku-20241022-v1:0 | | | |

## 1. 환경 재생성 (NFR11.1)

1. `scripts/up`을 실행하고 모든 Pod가 정상이 되는지 봅니다.
2. `scripts/down`으로 지운 뒤 `scripts/up` 한 명령으로 다시 만들어 모든 Pod가 정상이 되는지 확인합니다.

| 항목 | 기준 | 결과 | 날짜 |
|------|------|------|------|
| 첫 `up` | 모든 Pod 정상 | | |
| `down` 후 `up` | 한 명령으로 모든 Pod 정상 | | |

## 2. 메모리와 디스크 (NFR6.1, NFR6.2, NFR6.4)

절차: `.wslconfig`에 `memory=8GB`를 설정하고 WSL을 재시작하며 다른 프로그램을 종료합니다. `scripts/up` 뒤 10분 기다립니다. Windows PowerShell에서 `.\scripts\measure-memory.ps1 -OutFile .\measure-idle.csv`로 유휴 값을 잰 뒤 Ctrl+C로 멈춥니다. 이어서 시나리오 (a)를 주입하는 동안 `-OutFile .\measure-scenario-a.csv`로 기록하고, 대상 앱 오류율이 알림 기준을 넘어 알림이 발생하고 5분 지날 때까지 둡니다. 5GB를 넘으면 관측 보존과 한도를 낮추거나 대상 앱을 Online Boutique로 바꿉니다(NFR6.3).

| 항목 | 기준 | 측정값 | 판정 |
|------|------|--------|------|
| VmmemWSL 유휴 최대 | 5120MB 이하 | | |
| VmmemWSL 시나리오 (a) 주입 중 최대 | 5120MB 이하 | | |
| Windows 메모리 여유 | 기록만 | | - |
| WSL2 가상 디스크 사용량 | 기록만 | | - |
| 호스트 C: 남은 디스크 | 10GB 이상 | | |
| Pod 메모리 합계 알림(4.5GB) 발생 여부 | 기록만 | | - |
| cAdvisor 지표 수집 여부 | 수집됨(아니면 `kubectl top`으로 대체) | | |

## 3. 백업과 복원 (NFR8.1)

`scripts/restore-check`를 실행합니다. 성공하면 테이블 목록, 행 수, pgvector 거리 질의가 일치한 것입니다. 이어서 `scripts/backup-db u0-check`로 `~/.aiops/backups/`에 파일이 생기는지 봅니다.

| 항목 | 기준 | 결과 | 날짜 |
|------|------|------|------|
| `restore-check` | 목록, 행 수, pgvector 질의 일치 | | |
| `backup-db` 저장 파일 | 파일 생성, 권한 600 | | |

## 4. Bedrock 호출 (NFR1.2, NFR7.7)

`scripts/check-bedrock`을 실행합니다. 막히면 같은 계정의 다른 Claude 모델이나 다른 리전을 쓰며, 다른 리전이면 NFR11도 함께 고칩니다.

| 항목 | 기준 | 결과 |
|------|------|------|
| 모델 ID | 기록 | |
| 소요 시간 | 20초 이내 | |
| 성공 여부 | 성공 | |
| IAM 정책 | 모델 호출 권한만(`bedrock:InvokeModel` 등) | |

## 5. 알림 지연 (NFR1.1)

`kubectl -n aiops create configmap alert-path-test-switch`로 테스트 알림을 켭니다. `kubectl -n aiops logs deploy/alert-receiver`의 `arrivedAt`와 `startsAt` 차이를 잽니다. 끝나면 ConfigMap을 지우고 5회 반복합니다. `for:` 대기와 평가 간격은 이 예산에 넣지 않습니다.

| 회차 | startsAt | arrivedAt | 지연(초) | 10초 이내 |
|------|----------|-----------|----------|-----------|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |
| 4 | | | | |
| 5 | | | | |

## 6. 권한 확인 (NFR7.6)

```
kubectl auth can-i get secret/postgres-admin --as=system:serviceaccount:aiops:sa-agent -n aiops
kubectl auth can-i get secret/postgres-admin --as=system:serviceaccount:aiops:sa-executor -n aiops
kubectl auth can-i get secret/postgres-admin --as=system:serviceaccount:aiops:sa-evaluator -n aiops
```

| ServiceAccount | 기준 | 결과 |
|----------------|------|------|
| sa-agent | no | |
| sa-executor | no | |
| sa-evaluator | no | |
| `scripts/check-secret-refs` | 통과 | |
| 로그와 화면에 비밀 값이 나오지 않음 | `secrets-apply` 출력 확인 | |

## 7. 저장소 설정 (NFR7.2, NFR9.1)

| 항목 | 기준 | 결과 | 날짜 |
|------|------|------|------|
| secret scanning push protection | 켜짐(설정 화면 확인). 못 켜면 로컬 pre-commit 비밀 값 검사를 쓰고 기록 | | |
| 첫 PR에서 CI 통과 | `ci` 워크플로의 `lint-test`와 `secret-scan` 통과 | | |
| 브랜치 보호(Rulesets) | 첫 CI 통과 뒤 `lint-test`를 필수 검사로 지정. 못 쓰면 사람이 병합 전 CI 통과 확인 | | |
| 태그 갱신 방식 결정 | 1) 우회 허용 주체 2) 태그 갱신 PR 자동 병합 3) `deploy` 브랜치(팀 방식 변경이라 사람이 결정). 가능한 방식과 이유 기록 | | |
| GHCR 공개 전환 | U1의 첫 이미지 게시 때 패키지 가시성을 공개로 변경 | (U1) | |
| `repoURL` 실제 값으로 교체 | `example-owner` 없음 | | |

## 8. 로그 조회와 대상 앱

| 항목 | 기준 | 결과 |
|------|------|------|
| Loki 로그 한 번 조회 | HTTP API 또는 logcli로 로그가 나옴 | |
| 대상 앱 선택 | 기존 이커머스 MSA를 하루 안에 정상 구동하지 못하면 Online Boutique | |
| 대상 앱 첫 동기화 | `argocd app sync target-app --core` 성공 | |
