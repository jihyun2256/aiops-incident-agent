# U0 확인 절차와 결과 기록

사람이 직접 실행하는 절차입니다. 0단계와 1단계 첫 `up`은 2026-12-11에, 1단계 `down` 후 `up`과 2단계 유휴 측정은 2026-12-14에 사람이 직접 확인한 결과를 채웠습니다. 2단계의 시나리오 (a) 측정과 3~8단계는 아직 실행하지 않아 비어 있습니다. 결과는 실행한 사람이 채웁니다.

**먼저 할 일**: `config/versions.yaml`의 버전은 온라인 확인 없이 정했습니다. 아래 0번에서 각 버전이 실제로 존재하고 서로 호환되는지 확인하고, 바꿨다면 `deploy/`의 이미지 태그와 `deploy/argocd/apps/chaos-mesh.yaml`의 차트 버전도 같은 값으로 고친 뒤 `.venv\Scripts\python.exe -m pytest tests/u0 -q`(가상 환경은 `docs/u0-environment.md`의 "Python 가상 환경" 참고)가 통과하는지 봅니다.

## 알려진 한계 (확인 전에 읽기)

- 로컬 kind에서는 NetworkPolicy가 강제되지 않습니다. 토큰, 계정과 Secret 분리, Decision 재확인으로 보완합니다. EKS에서는 강제합니다.
- Secret 마운트는 Pod 명세가 정하며 ServiceAccount의 RBAC가 아닙니다. 통제의 신뢰 기반은 ArgoCD 권한, `main` 병합, PR 검토, `check-secret-refs`입니다.
- 알림 웹훅(계약 C6)에는 호출자 인증이 없습니다. 인증은 U1과 U3 설계에서 정합니다.

## 0. 도구 버전 확인 (NFR11.1)

| 도구 | versions.yaml 값 | 존재 확인 | 호환 확인 | 바꾼 값 |
|------|------------------|-----------|-----------|---------|
| kind / Kubernetes 노드 이미지 | v0.25.0 / v1.31.2 | kind v0.25.0, kubectl v1.31.2 확인 (2026-12-11) | | |
| helm | (versions.yaml 값 없음) | v3.22.2 확인 (2026-12-11) | | |
| docker 서버 | (versions.yaml 값 없음) | linux/amd64 확인 (2026-12-11) | | |
| WSL 메모리 | 기록만 | total 7.8Gi 확인 (2026-12-11) | | |
| PostgreSQL pgvector 이미지 | 0.8.0-pg16 | | | |
| ArgoCD (core-install) | v2.13.2 | | | |
| Chaos Mesh 차트 | 2.7.0 | | | |
| Prometheus / Alertmanager | v3.0.1 / v0.27.0 | | | |
| kube-state-metrics | v2.14.0 | | | |
| Loki / Promtail | 3.3.2 / 3.3.2 | | | |
| Bedrock 모델 ID (`check-bedrock` 기본값) | us.anthropic.claude-haiku-4-5-20251001-v1:0 | | | |

## 1. 환경 재생성 (NFR11.1)

1. `scripts/up`을 실행하고 모든 Pod가 정상이 되는지 봅니다.
2. `scripts/down`으로 지운 뒤 `scripts/up` 한 명령으로 다시 만들어 모든 Pod가 정상이 되는지 확인합니다.

| 항목 | 기준 | 결과 | 날짜 |
|------|------|------|------|
| 첫 `up` | 모든 Pod 정상 | 최종 실행에서 "모든 플랫폼 Pod 가 정상입니다" 확인 (아래 비고의 문제 5건을 고친 뒤) | 2026-12-11 |
| `down` 후 `up` | 한 명령으로 모든 Pod 정상 | 통과. `down` 후 `up`을 실행해 "모든 플랫폼 Pod 가 정상입니다"로 완료, 소요 약 10분. 완료 직후 모든 Pod의 AGE가 10분 이내(이전 클러스터는 3d)라 재생성을 확인함. 새 클러스터라 이미지를 다시 받아 대기가 길었음(loki 이미지 약 3분). chaos-mesh는 첫 배포 중 ReplicaSet이 3번 교체된 뒤 안정됨 | 2026-12-14 |

비고: `bash scripts/up`을 반복 실행하며 발견해 고친 문제 5건입니다.

1. Bedrock 모델 ID 수정
2. `example-owner` 검사가 `repoURL` 줄만 보도록 수정
3. default AppProject 설정 수정
4. ArgoCD 컨트롤러 OOM 해결 (메모리 요청/한도 조정)
5. promtail의 HOSTNAME 문제 수정

## 2. 메모리와 디스크 (NFR6.1, NFR6.2, NFR6.4)

절차: `.wslconfig`에 `memory=8GB`를 설정하고 WSL을 재시작하며 다른 프로그램을 종료합니다. `scripts/up` 뒤 10분 기다립니다. Windows PowerShell에서 `.\scripts\measure-memory.ps1 -OutFile .\measure-idle.csv`로 유휴 값을 잰 뒤 Ctrl+C로 멈춥니다. 이어서 시나리오 (a)를 주입하는 동안 `-OutFile .\measure-scenario-a.csv`로 기록하고, 대상 앱 오류율이 알림 기준을 넘어 알림이 발생하고 5분 지날 때까지 둡니다. 5GB를 넘으면 관측 보존과 한도를 낮추거나 대상 앱을 Online Boutique로 바꿉니다(NFR6.3).

| 항목 | 기준 | 측정값 | 판정 |
|------|------|--------|------|
| VmmemWSL 유휴 최대 | 5120MB 이하 | 2153MB (2026-12-14, `up` 완료 10분 후, 20회 측정) | 통과 |
| VmmemWSL 시나리오 (a) 주입 중 최대 | 5120MB 이하 | 미실행(대상 앱이 없음. 8단계 이후 측정) | |
| Windows 메모리 여유 | 기록만 | 2302MB / 전체 16116MB | - |
| WSL2 가상 디스크 사용량 | 기록만 | docker_data.vhdx 11.95GB, docker-desktop ext4.vhdx 0.09GB, Ubuntu 배포판 AppData\Local\wsl\{배포판 ID}\ext4.vhdx 3.02GB (2026-12-14 재측정에서 확인) | - |
| 호스트 C: 남은 디스크 | 10GB 이상 | 31.2GB | 통과 |
| Pod 메모리 합계 알림(4.5GB) 발생 여부 | 기록만 | 미실행(대상 앱이 없음). 유휴 합계 약 1349MB로 기준 4.5GB 대비 여유 있음 | - |
| cAdvisor 지표 수집 여부 | 수집됨(아니면 `kubectl top`으로 대체) | 수집됨. `kubectl top pods -A`는 "Metrics API not available"(metrics-server 미설치, 예상된 결과)이라 아래 대체 절차로 확인 | 통과 |

네임스페이스별 Pod 메모리(유휴, 2026-12-14, MB): kube-system 676, argocd 351, aiops 276, chaos-mesh 37, local-path-storage 8, 합계 약 1349.

**`kubectl top` 대체 절차**: metrics-server가 없으므로 Prometheus에서 네임스페이스별 `container_memory_working_set_bytes` 합계를 조회합니다. 결과 값의 단위는 바이트입니다.

```
kubectl -n aiops exec statefulset/prometheus -- wget -qO- 'http://localhost:9090/api/v1/query?query=sum%20by%20(namespace)(container_memory_working_set_bytes%7Bcontainer!%3D%22%22%7D)'
```

## 3. 백업과 복원 (NFR8.1)

`scripts/restore-check`를 실행합니다. 성공하면 테이블 목록, 행 수, pgvector 거리 질의가 일치한 것입니다. 이어서 `scripts/backup-db u0-check`로 `~/.aiops/backups/`에 파일이 생기는지 봅니다.

| 항목 | 기준 | 결과 | 날짜 |
|------|------|------|------|
| `restore-check` | 목록, 행 수, pgvector 질의 일치 | 통과. 새 클러스터에서 테이블 목록, 행 수, pgvector 거리 질의 일치, 종료 코드 0. 재생성 전 클러스터에서도 같은 결과 | 2026-12-14 |
| `backup-db` 저장 파일 | 파일 생성, 권한 600 | 통과. `backup-db u0-check` 종료 코드 0, `~/.aiops/backups/`에 파일 생성, 폴더 700, 파일 600 | 2026-12-14 |

## 4. Bedrock 호출 (NFR1.2, NFR7.7)

`scripts/check-bedrock`을 실행합니다. 막히면 같은 계정의 다른 Claude 모델이나 다른 리전을 쓰며, 다른 리전이면 NFR11도 함께 고칩니다.

| 항목 | 기준 | 결과 |
|------|------|------|
| 모델 ID | 기록 | us.anthropic.claude-haiku-4-5-20251001-v1:0 (리전 us-east-1, 2026-12-14) | |
| 소요 시간 | 20초 이내 | 4.6초 (통과) | |
| 성공 여부 | 성공 | 성공, `bash scripts/check-bedrock` 종료 코드 0 | |
| IAM 정책 | 모델 호출 권한만(`bedrock:InvokeModel` 등) | 충족. Bedrock 전용 IAM 사용자, 허용 권한은 `bedrock:InvokeModel`만. 리소스는 교차 리전 추론 프로필 1개와 us-east-1, us-east-2, us-west-2의 Haiku 4.5 파운데이션 모델 ARN 3개 (2026-12-14) |

## 5. 알림 지연 (NFR1.1)

`kubectl -n aiops create configmap alert-path-test-switch`로 테스트 알림을 켭니다. `kubectl -n aiops logs deploy/alert-receiver`의 `arrivedAt`와 `startsAt` 차이를 잽니다. 끝나면 ConfigMap을 지우고 5회 반복합니다. `for:` 대기와 평가 간격은 이 예산에 넣지 않습니다.

| 회차 | startsAt | arrivedAt | 지연(초) | 10초 이내 |
|------|----------|-----------|----------|-----------|
| 1 | (기록 안 함) | (기록 안 함) | 5.50 | 예 |
| 2 | (기록 안 함) | (기록 안 함) | 5.57 | 예 |
| 3 | (기록 안 함) | (기록 안 함) | 5.64 | 예 |
| 4 | (기록 안 함) | (기록 안 함) | 5.73 | 예 |
| 5 | (기록 안 함) | (기록 안 함) | 5.83 | 예 |

결과: 통과(5회 모두 10초 이내, 2026-12-14). 지연은 `arrivedAt - startsAt`이며 `group_wait` 5s와 일치합니다. 회차 사이에 180초 기다렸고, 매 회차 `alert-path-test-switch` ConfigMap을 지웠으며 지금은 남아 있지 않습니다.

## 6. 권한 확인 (NFR7.6)

```
kubectl auth can-i get secret/postgres-admin --as=system:serviceaccount:aiops:sa-agent -n aiops
kubectl auth can-i get secret/postgres-admin --as=system:serviceaccount:aiops:sa-executor -n aiops
kubectl auth can-i get secret/postgres-admin --as=system:serviceaccount:aiops:sa-evaluator -n aiops
```

| ServiceAccount | 기준 | 결과 |
|----------------|------|------|
| sa-agent | no | no (통과, 2026-12-15. ServiceAccount 존재 확인) |
| sa-executor | no | no (통과, 2026-12-15. ServiceAccount 존재 확인) |
| sa-evaluator | no | no (통과, 2026-12-15. ServiceAccount 존재 확인) |
| `scripts/check-secret-refs` | 통과 | 통과. "통과: Secret 참조가 표와 일치합니다", 종료 코드 0 (2026-12-15) |
| 로그와 화면에 비밀 값이 나오지 않음 | `secrets-apply` 출력 확인 | 통과. `secrets-apply` 재실행 출력에 Secret 이름과 키 이름만 나오고 비밀 값은 나오지 않음 (2026-12-15) |

## 7. 저장소 설정 (NFR7.2, NFR9.1)

| 항목 | 기준 | 결과 | 날짜 |
|------|------|------|------|
| secret scanning push protection | 켜짐(설정 화면 확인). 못 켜면 로컬 pre-commit 비밀 값 검사를 쓰고 기록 | 통과. GitHub 설정 화면에서 켜짐 확인 | 2026-12-15 |
| 첫 PR에서 CI 통과 | `ci` 워크플로의 `lint-test`와 `secret-scan` 통과 | 통과. PR #3에서 `lint-test`와 `secret-scan` 모두 통과 | 2026-12-15 |
| 브랜치 보호(Rulesets) | 첫 CI 통과 뒤 `lint-test`를 필수 검사로 지정. 못 쓰면 사람이 병합 전 CI 통과 확인 | 통과. 규칙 `protect-main`(Active, 대상: 기본 브랜치 main). 필수 검사 `lint-test`, `secret-scan`. PR 필수(승인 0명), force push 차단, 삭제 제한. Bypass list 비움(U1 태그 갱신 방식 결정 때 다시 검토). 비고: PR #3은 설정 전에 병합돼 실제 동작은 PR #4에서 확인함. 처음에 규칙 이름 3개(Block force pushes, Require a pull request before merging, Restrict deletions)를 필수 검사 목록에 잘못 넣어 PR #4 병합이 막혔고, 필수 검사에서 지운 뒤 체크박스 규칙으로만 켜서 해결함 | 2026-12-15 |
| 태그 갱신 방식 결정 | 1) 우회 허용 주체 2) 태그 갱신 PR 자동 병합 3) `deploy` 브랜치(팀 방식 변경이라 사람이 결정). 가능한 방식과 이유 기록 | (U1) U1 이미지 게시 워크플로를 만들 때 결정 | |
| GHCR 공개 전환 | U1의 첫 이미지 게시 때 패키지 가시성을 공개로 변경 | (U1) | |
| `repoURL` 실제 값으로 교체 | `example-owner` 없음 | 통과. `example-owner` 없음, `up`의 placeholder 검사가 같은 값을 확인 | 2026-12-15 |

## 8. 로그 조회와 대상 앱

| 항목 | 기준 | 결과 |
|------|------|------|
| Loki 로그 한 번 조회 | HTTP API 또는 logcli로 로그가 나옴 | |
| 대상 앱 선택 | 기존 이커머스 MSA를 하루 안에 정상 구동하지 못하면 Online Boutique | |
| 대상 앱 첫 동기화 | `argocd app sync target-app --core` 성공 | |

### 다음 세션 준비 (8단계)

순서: 로그 조회 → 대상 앱 선택 → 첫 동기화. 아래 명령은 이 저장소의 설정(Loki Service `loki.aiops:3100`, 대상 앱 Application `target-app`, 경로 `deploy/target-app/`)에서 도출한 예시이며, 실제 실행으로 확인하지 않았습니다.

1. **Loki 로그 한 번 조회**
   - 준비: `kubectl -n aiops get pods`로 `loki`와 `promtail` Pod가 Running인지 확인합니다.
   - 조회 예시(WSL): `kubectl -n aiops port-forward svc/loki 3100:3100`를 열어 두고 다른 터미널에서 `curl -G -s http://localhost:3100/loki/api/v1/query_range --data-urlencode 'query={namespace="kube-system"}' --data-urlencode 'limit=5'`.
   - 통과 기준: 응답에 로그 줄이 1개 이상 나옵니다. 비어 있으면 promtail 수집(라벨, 노드 이름 설정)부터 확인합니다.
2. **대상 앱 선택**
   - 기본 시도: 기존 이커머스 MSA를 kind에서 하루 안에 정상 구동합니다. 못 하면 Online Boutique로 전환합니다(요구사항 판단 시점은 Construction 첫 Unit 시작).
   - 판단에 쓸 것: 모든 Pod Running 여부, 구동까지 걸린 시간, 메모리(2단계 시나리오 (a)와 NFR6.3: 5GB 초과 시 Online Boutique), 장애 주입 대상으로 삼을 서비스가 있는지.
   - 결정은 이유와 함께 이 표에 기록합니다.
3. **대상 앱 첫 동기화**
   - 선택한 앱의 매니페스트를 `deploy/target-app/`에 넣고 PR로 `main`에 병합합니다(현재 이 폴더에는 `README.md`만 있습니다. ArgoCD는 `main`을 봅니다).
   - `argocd app sync target-app --core` 실행. 자동 동기화는 꺼져 있으므로 사람이 한 번 실행합니다.
   - 통과 기준: 명령 성공, `target-app` 네임스페이스의 모든 Pod Running.
4. **8단계 뒤에 이어서 할 것**: 2단계 시나리오 (a) 메모리 측정(`measure-scenario-a.csv`)과 Pod 메모리 합계 알림(4.5GB) 확인.
