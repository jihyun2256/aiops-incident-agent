## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-10T08:13:11Z
**Iteration:** 2
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Critical | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/infrastructure-design/cicd-pipeline.md > 태그 갱신 커밋과 브랜치 보호 (단계 8, 우선순위 표) | 두 해결 방식 모두 같은 문서의 필수 검사 규칙과 충돌한다. (1) 차선인 "태그 갱신 PR 자동 병합"은 `[skip ci]`와 매니페스트 경로 제외 때문에 Ruff와 pytest가 그 PR에서 실행되지 않아 필수 검사가 영원히 대기 상태로 남고 병합되지 않는다. 표의 "PR과 CI가 한 번 더 돈다"는 설명도 단계 8의 "CI 재실행 없음"과 모순이다. 또 `GITHUB_TOKEN`으로 만든 PR과 push는 GitHub 정책상 다른 워크플로를 트리거하지 않는다. (2) 우선 방식인 Rulesets의 "GitHub Actions 우회"는 개인 계정 저장소에서 `GITHUB_TOKEN` 작성자를 우회 대상으로 지정할 수 있는지 설계가 확인하지 않았고, 구현 때 확인한다고만 적었다. 따라서 구현 가능한 경로가 하나도 보장되지 않는다. | 구현 가능한 경로를 하나 확정한다. 예: 우회 가능한 주체를 명시한 GitHub App 토큰이나 배포 키를 쓰거나, 태그 갱신 PR을 별도 토큰으로 만들고 경로 제외 대신 필수 검사가 항상 보고되게 하는 식이다. 선택한 경로의 작성자, 토큰 권한, 필수 검사 충족 방법을 적고 단계 8의 CI 재실행 설명과 일치시킨다. 비밀 값 최소화 원칙(`GITHUB_TOKEN`만 사용)을 바꾸게 되면 비밀 값 표도 함께 고친다. | Resolved (reviewer) |
| R-02 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/infrastructure-design/monitoring-design.md > Alerts, 및 infrastructure-specification.md > Infrastructure Services의 Alertmanager | 플랫폼 알림을 에이전트 흐름에서 분리한다고 했지만 라우팅 설계가 없다. Alertmanager의 수신처는 에이전트 웹훅 하나로만 적혀 있어, 매처 없는 기본 경로가 모든 알림(플랫폼 알림 포함)을 웹훅으로 보낼 수 있다. "Alertmanager 화면에서 확인"하려면 무시용 수신처(null receiver)가 있는 명시적 경로가 필요하다. 또 NFR1.1은 모든 알림 규칙에 `serviceName`과 `alertRule` 라벨을 필수로 하는데 플랫폼 알림이 이 라벨을 갖는지, 갖는다면 무엇으로 구분하는지가 없다. Alertmanager 자신이나 Prometheus가 내려간 경우의 알림은 스스로 전달할 수 없다는 점도 다루지 않았다. | 경로 트리를 표로 적는다: 기본 경로는 무시용 수신처, 장애 시나리오 알림(예: 전용 라벨 `route=agent`)만 에이전트 웹훅, 플랫폼 알림은 `route=platform`으로 무시용 수신처. 플랫폼 알림의 라벨 규칙과 NFR1.1 필수 라벨의 관계를 정하고, Prometheus와 Alertmanager 자체 이상은 사람이 직접 확인한다고 명시한다. | Resolved (reviewer) |
| R-03 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/infrastructure-design/infrastructure-specification.md > 자원 배분 표, 및 monitoring-design.md > Alerts, Metrics | "Pod가 5분 넘게 Ready가 아님" 알림과 노드 메모리 알림은 kube-state-metrics와 node-exporter(또는 동등한 수집기)가 있어야 만들 수 있는데, 서비스 표와 메모리 표에 둘 다 없고 알림 수신 Pod와 로그 수집기 외 추가 구성도 빠져 있다. 표 합계는 4.9GB로 5GB 기준과 0.1GB 차이이고, 통과 기준은 Pod 합이 아니라 VmmemWSL(WSL 커널과 파일 캐시 포함)이라 누락 구성과 오버헤드를 넣으면 5GB를 넘길 가능성이 높다. 또 "메모리 상한 접근" 알림은 8GB의 90%(7.2GB)에서 울려 5GB 통과 기준보다 훨씬 늦다. | 알림에 필요한 수집기를 서비스 표와 메모리 표에 추가하거나, 알림 조건을 수집기 없이 가능한 것으로 바꾼다. 표에 VmmemWSL 오버헤드(커널, 캐시) 항목을 따로 두고 합계를 다시 낸다. 메모리 알림 기준을 5GB 통과 기준에 맞춰 정한다. | Unresolved |
| R-04 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/infrastructure-design/traceability.json > upstream_ids | NFR6.2(측정 방법)와 NFR6.4(디스크 여유 10GB)는 U0 담당 요구사항이고 monitoring-design.md에 지표와 기준이 있는데 `upstream_ids`와 `coverage`에 없다. 나머지 ID(NFR1.1~NFR11.2, NFR2.x, NFR7.x)는 원 요구 문서의 ID와 일치하고 대상 문서도 실제 존재한다. NFR1.2는 U0 담당인데 N/A 사유가 "클러스터 인프라가 아님"뿐이라 `bedrock` Secret과 확인 스크립트가 어디서 다뤄지는지 대상이 없다. | NFR6.2, NFR6.4를 OK로 추가하고 대상 위치를 적는다. NFR1.2와 NFR7.7의 N/A 사유에 해당 내용이 있는 security-design.md의 절을 명시한다. | Resolved (reviewer) |
| R-05 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/infrastructure-design/infrastructure-specification.md > 비밀 값 관련 설계 변경, 및 nfr-design/security-design.md > 환경 재생성 | 공개 저장소로 바꾸면서 `argocd-repo`를 만들지 않는다고 했지만, 상위 문서의 `up` 5단계는 여전히 `argocd-repo` Secret을 쓴다고 적혀 있어 두 문서가 어긋난다. 공개 이미지 결정은 GHCR 패키지가 첫 게시 때 기본 비공개이므로 공개 전환과 저장소 연결 단계가 없으면 이미지 가져오기가 실패한다는 점도 파이프라인에 없다. 공개 저장소에 올라가는 매니페스트(Secret 이름, Slack 사용자 허용 목록 위치)에 식별 정보가 들어가지 않는다는 확인도 없다. 비밀 값이 저장소와 이미지에 없다는 큰 방향은 일관된다. | `up` 단계 설명에 공개 저장소일 때 `argocd-repo`를 건너뛴다고 한 줄 적거나 명시적 조건으로 둔다. 파이프라인 단계 7에 "첫 게시 후 패키지를 공개로 전환" 확인을 추가한다. 허용 목록 같은 값은 저장소가 아닌 Secret이나 설정으로 둔다고 명시한다. | Unresolved |
| R-06 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/infrastructure-design/cicd-pipeline.md > 단계 8, 비밀 값과 CI | 병합이 연달아 일어날 때 태그 갱신 push가 충돌하는 경우(동시 실행 제어, 재시도)가 없다. 워크플로 권한이 `contents: write`, `packages: write`로 적혀 있어 PR 검사 작업까지 쓰기 권한을 갖는지 불분명하다(공개 저장소의 포크 PR 위험). | 병합 후 작업에만 쓰기 권한을 주고 PR 작업은 `contents: read`로 제한한다. 태그 갱신 작업에 동시 실행 그룹을 둔다. | Resolved (reviewer) |
| R-07 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/infrastructure-design/cicd-pipeline.md > 태그 갱신 커밋과 브랜치 보호 (2번 방식), 마지막 권한 항목 | 권한 항목이 태그 갱신 작업에 `contents: write`와 `packages: write`만 준다. 2번 방식(PR 생성과 자동 병합)에는 `pull-requests: write`와 저장소의 자동 병합 허용 설정이 필요한데 적혀 있지 않다. 또 `packages: write`는 이미지 푸시 작업의 권한이라 태그 갱신 작업에 줄 이유가 불분명하다. | 이미지 푸시 작업과 태그 갱신 작업의 권한을 나누어 적고, 2번 방식에 필요한 `pull-requests: write`와 자동 병합 설정을 U0 확인 항목에 추가한다. | New |

> R-01 Reviewer note: cicd-pipeline.md의 "태그 갱신 커밋과 브랜치 보호"가 `GITHUB_TOKEN` push와 PR이 워크플로를 실행시키지 않는다는 사실을 명시하고 세 방식을 우선순위로 비교한다. 2번(자동 병합 PR)은 검사를 실행시키는 앱 토큰 또는 PAT와 `[skip ci]` 및 경로 제외 금지라는 전제가 분명하고, 1번(Rulesets 우회)은 개인 저장소에서 `GITHUB_TOKEN` 우회가 미확인이라 앱 토큰이 필요할 수 있음을 적었다. 따라서 토큰이 확실히 구현 가능한 경로가 최소 하나 있다. 문서 내부도 일관된다. 루프 방지(`paths-ignore: deploy/**`), "CI는 `GITHUB_TOKEN`만 쓴다" 원칙의 예외, 단계와 통과 관문 요약이 서로 맞는다. 선택을 U0 구현으로 미루는 것은 [assumption]으로 표시되어 있어 허용한다.

> R-02 Reviewer note: Alertmanager 기본 수신처가 `null`이고 `incident="true"` 알림만 웹훅으로 가며, 플랫폼 알림은 해당 라벨을 붙이지 않는다고 spec과 monitoring-design.md가 일치하게 적었다. 장애 알림의 필수 라벨(`incident`, `serviceName`, `alertRule`)도 명시됐다. 남은 한계: Prometheus나 Alertmanager 자신의 중단은 Prometheus 평가 알림으로 잡을 수 없다. 다만 알림이 `null`로 가는 개발 환경이라 차단 사유는 아니다.

> R-03 Reviewer note: kube-state-metrics 행(0.05GB)과 WSL2와 Docker 오버헤드 행(0.4GB)이 추가되어 합계 4.55GB 계산이 맞고 node-exporter 제외 사유도 적혔다. 남은 문제는 "Pod 메모리 합계 경고" 4.5GB가 "5GB 통과 기준보다 먼저 알림"이라는 설명과 맞지 않는 것이다. 이 지표는 Pod 합이라 kind 노드(0.9GB)와 오버헤드(0.4GB)가 빠지므로, Pod 합 4.5GB는 VmmemWSL로 약 5.8GB에 해당한다. 통과 기준은 사람이 읽는 VmmemWSL이라 차단 사유는 아니다.

> R-04 Reviewer note: traceability.json에 NFR6.2, NFR6.4가 OK로 추가되었고, NFR1.2와 NFR7.7의 N/A 사유에 각각 security-design.md 포인터가 들어갔다.

> R-05 Reviewer note: 공개 저장소 결정에 따른 `argocd-repo` 불필요 선언과 "이 문서가 우선한다"는 문구, GHCR 패키지 공개 전환 단계는 반영되었다. 남은 문제는 공개 매니페스트에 들어갈 식별 값(Slack 사용자 ID 허용 목록, AWS 계정 ID와 리전 등)을 어디에 둘지 다루지 않은 것이다. 지금은 비밀 값 금지만 적혀 있다.

> R-06 Reviewer note: `concurrency: deploy-tags`(cancel-in-progress 끔)와 push 거부 시 재시도, 작업별 최소 권한(PR 검사는 `contents: read`만)이 추가되었다.

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| (없음) | 검증 도구가 제공되지 않음 | 자원 배분 합계(0.9+0.4+0.4+0.5+0.05+0.05+0.35+0.4+0.3+1.2=4.55GB)는 직접 계산해 맞음을 확인했다. traceability.json의 대상 문서 참조도 읽어서 확인했다. |

### Summary

Critical 항목이 없고 Major 항목이 없으며, 열린 항목은 모두 Minor(R-03, R-05, 새 항목)다. 이전 Critical인 태그 갱신 경로는 전제와 토큰 요건이 명시되어 구현 가능한 경로가 있다. 따라서 READY로 판단한다.
