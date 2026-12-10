## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-10T07:54:00Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-design/security-design.md > 3. 환경 운영 설계 > 메모리와 디스크 측정, 알림 경로 | NFR6.2와 NFR1.1의 측정은 "시나리오 (a) 주입"과 "대상 앱 오류율이 알림 기준을 넘는 알림 규칙"에 의존한다. unit-of-work.md는 이 주입을 U0의 수동 스크립트(예: 잘못된 이미지 태그 배포)로 정했다. 그런데 설계에는 이 주입 스크립트, 이를 발생시키는 알림 규칙(조건, `for:`, 평가 간격), 알림 규칙 소유 위치가 없다. 개발자가 추측해야 측정을 시작할 수 있다. | 시나리오 (a) 주입 스크립트(`scripts/inject-a` 등)의 입력과 해제 방법, 이를 감지하는 알림 규칙의 조건과 `for:`, 평가 간격과 파일 위치를 한 절로 적고, U5가 이 역할을 이어받는 경계를 한 줄로 적는다. | New |
| R-02 | Minor | security-design.md > 알림 경로 | 시작 시점을 "Alertmanager가 알림을 받은 시각(알림의 `startsAt`)"이라 했다. `startsAt`은 Prometheus가 알림을 firing으로 판정한 시각이며 Alertmanager의 수신 시각이 아니다. 평가 간격이 커지면 측정값에 평가 간격이 섞인다. | 시작 시점을 `startsAt`으로 쓸 것이라면 "Prometheus가 firing으로 판정한 시각"이라 고쳐 쓰고, 평가 간격을 짧게 둔다는 조건을 같이 적는다. | New |
| R-03 | Minor | security-design.md > 알림 경로 | U0은 수신 Pod로 측정하고, 주소는 "에이전트 Service의 DNS 이름"이라 적었다. U0에 에이전트 Service가 없으므로 수신 Pod가 그 이름을 쓰는지, U1이 Alertmanager 수신처를 언제 바꾸는지 정해져 있지 않다. U0과 U1의 인계가 모호하다. | 수신처 이름(수신 Pod의 Service 이름)과 U1이 에이전트 Service로 바꾸는 시점과 담당을 한 줄로 적는다. | New |
| R-04 | Minor | security-design.md > 환경 재생성 (up 단계 5~6) | `up`은 ArgoCD 설치 후 "ArgoCD가 `main`의 매니페스트를 반영"한다고만 적었다. ArgoCD가 `main`을 보게 하는 최상위 Application(또는 app-of-apps) 매니페스트를 누가 어느 단계에서 만드는지, 동기화 완료를 어떻게 기다리는지가 없다. | 단계 5에 최상위 Application 적용과 동기화 대기를 넣는다. 재생성은 `main`에 병합된 내용만 만든다는 점도 적는다. | New |
| R-05 | Minor | security-design.md > 백업과 복원 확인, 환경 재생성 | `backup-db <label>`이 어느 데이터베이스를 덤프하는지(인자)가 없는데, 복원 확인은 임시 데이터베이스를 덤프해야 한다. 또 `down`은 클러스터와 PostgreSQL 데이터를 지우는데 평가 기간 보호는 "원칙"뿐이어서 NFR8.1(평가 기간 기록 삭제 금지)의 실수 삭제를 막지 못한다. 백업 폴더 권한도 없다. | `backup-db`에 데이터베이스 이름 인자를 정의한다. `down`이 실행 전에 확인을 받거나 백업 실행 여부를 점검하게 한다. 백업 폴더는 chmod 700으로 둔다. | New |
| R-06 | Minor | security-design.md > 1. 비밀 값 목록 표와 2. RBAC | 표 머리글이 "읽는 ServiceAccount"인데 본문은 Secret 접근이 Pod 명세 참조로 정해지고 `automountServiceAccountToken: false`라 SA가 Secret을 읽지 않는다고 한다. `kubectl auth can-i ... = no`는 Role이 없으면 항상 `no`라 Pod 명세 오참조를 잡지 못한다(잡는 것은 `check-secret-refs`). NFR7.6의 현재 문구(Pod 명세가 주된 통제)와는 일치한다. | 표 머리글을 "참조하는 Pod의 ServiceAccount"로 바꾸고, `can-i` 확인은 Role 미부여 확인이라 보조라고 적는다. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| (없음) | 검증 도구가 제공되지 않음 | traceability.json의 `upstream_ids` 22개를 두 요구사항 문서의 ID와 직접 대조함. 모두 존재하고 `NFR11.2`만 N/A(U6)이며 사유가 적혀 있다. 나머지 21개는 security-design.md의 해당 절로 연결됨 |

### Summary

ID 추적과 NFR7.6 문구와의 일치(Pod 명세 참조가 주된 통제이고 관리자 Secret은 비연결, ArgoCD를 신뢰 기반으로 인정)는 맞고 백업, 측정, CI 설계도 NFR 기준을 충족한다. 가장 큰 공백은 NFR1.1과 NFR6.2의 측정에 필요한 시나리오 (a) 주입과 알림 규칙 설계가 없다는 점(Major 1건)이며, 나머지는 Minor라서 READY이다.
