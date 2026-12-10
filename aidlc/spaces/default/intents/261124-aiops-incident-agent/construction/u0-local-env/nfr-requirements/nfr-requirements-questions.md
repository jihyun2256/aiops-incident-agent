# NFR Requirements Questions: U0 로컬 환경과 위험 확인

U0(u0-local-env)은 서비스 코드가 없는 환경 준비 Unit입니다. kind 클러스터, 경량 관측 구성, PostgreSQL(pgvector 포함), ArgoCD, 대상 앱, Chaos Mesh, GitHub Actions CI를 마련하고 메모리 실측, Bedrock 호출 확인, 대상 앱 전환 판단을 합니다. 그래서 이 Unit에서는 보안 요구사항과 기술 선택 결정만 만들고, 성능, 확장성, 안정성, 관측성 요구사항 문서는 서비스 Unit(U1 등)에서 다룹니다. 이 단계에서 정할 것은 환경이 지켜야 할 수치와 제약입니다. 기능 설계(Functional Design)는 U0에 만들 내용이 없어 건너뛰었습니다.

**Mode:** chat

## Q1. [운영] 로컬 메모리는 어떤 기준으로 통과시킬까요? (NFR6)

로컬 환경은 Windows Docker Desktop(WSL2)의 kind 단일 노드이고 WSL2 메모리 상한이 8GB(사용 가능 약 4.6GB)입니다. 이 안에 kind, PostgreSQL, 관측 도구, 대상 앱, ArgoCD, Chaos Mesh가 들어가고, 이후 U1에서 에이전트와 실행 서비스까지 올라갑니다. U0의 메모리 실측이 어떤 기준을 넘어야 "통과"인지 정해야 합니다.

A. 에이전트와 실행 서비스를 올릴 여유를 남깁니다. 측정한 전체 사용량이 사용 가능 메모리(약 4.6GB)의 70% 이하(약 3.2GB 이하)면 통과로 봅니다. 넘으면 관측 보존 기간과 한도를 낮추거나 대상 앱을 Online Boutique로 바꿉니다.
B. 같은 방식이되 기준을 80% 이하(약 3.7GB 이하)로 둡니다.
C. 기준 수치는 정하지 않고 측정만 하며, 통과 여부는 U0 끝에서 사람이 판단합니다.
X. Other (please specify)

[Answer]: Other. 4.6GB는 다른 프로그램을 켜 둔 상태의 Windows 여유 메모리였고, 작업 시에는 다른 프로그램을 닫고 WSL2 메모리 상한을 8GB로 설정합니다. 기준은 WSL2 상한 8GB로 하고, U0 환경(에이전트와 실행 서비스를 제외한 kind, PostgreSQL, 관측 도구, ArgoCD, Chaos Mesh, 대상 앱)의 측정 사용량이 5GB 이하이면 통과입니다. 측정은 작업 관리자의 VmmemWSL 값으로 하고, 이때 Windows 전체 메모리 여유도 함께 기록합니다. 넘으면 관측 보존 기간과 한도를 낮추거나 Online Boutique로 전환합니다.

## Q2. [보안] 비밀 값(Slack 토큰, Bedrock 자격 증명, DB 비밀번호)은 로컬에서 어떻게 다룰까요? (NFR7)

비밀 값은 코드에 두지 않고 환경 변수나 비밀 관리 도구로 주입해야 합니다(NFR7). 그런데 ArgoCD는 GitHub 저장소의 `main`을 보고 그대로 반영하므로, 비밀 값을 저장소에 커밋하면 안 됩니다.

A. 클러스터 안의 Kubernetes Secret을 사람이 스크립트로 한 번 만들어 넣고(값은 로컬 환경 변수나 커밋하지 않는 파일에서 읽음), 저장소에는 값이 빠진 템플릿만 둡니다. EKS에서는 AWS Secrets Manager로 바꿉니다.
B. Sealed Secrets 같은 암호화 도구를 클러스터에 설치해 암호화한 Secret을 저장소에 커밋합니다. 안전하지만 도구가 하나 늘고 메모리를 씁니다.
X. Other (please specify)

[Answer]: A. 추가로 GitHub 저장소의 secret scanning push protection을 켜서 비밀 값 커밋을 push 단계에서 막습니다.

## Q3. [보안] PostgreSQL 접근 계정은 U0에서 만들어 둘까요? (NFR2, NFR7)

Contract Design에서 저장소 접근은 세 갈래로 나뉩니다. 에이전트(읽기와 쓰기), 실행 서비스(필요한 테이블에만 쓰기, 검토에서 DB 전체 쓰기는 과하다고 지적됨), 평가 도구(조회 전용 뷰만 읽기). 이 계정들을 누가 언제 만드는지 정해야 합니다.

A. U0은 PostgreSQL을 띄우고 관리자 계정만 만듭니다. 계정 세 개와 권한은 테이블 스키마를 정하는 U1이 만듭니다. 스키마가 있어야 어떤 테이블에 어떤 권한을 줄지 정할 수 있기 때문입니다.
B. U0이 계정 세 개를 미리 만들고 권한은 비워 둡니다. U1이 스키마를 만들 때 권한을 채웁니다.
X. Other (please specify)

[Answer]: A.

## Q4. [개발] 관측 도구와 설치 도구의 버전은 어떻게 고정할까요?

"경량 관측 구성"은 알림 지표를 만들 지표 저장소와 로그 저장소가 필요합니다. 알림이 에이전트 웹훅으로 가는 형식(계약 C6)도 여기서 정해집니다. 버전을 고정하면 환경을 지우고 다시 만들어도 같은 결과가 나옵니다.

A. Prometheus와 Alertmanager(지표와 알림), Loki(로그)를 쓰고 Grafana는 설치하지 않습니다. 알림은 Alertmanager의 웹훅 형식으로 에이전트에 보냅니다. kind, Kubernetes, PostgreSQL(pgvector), ArgoCD, Chaos Mesh, 관측 도구의 버전을 저장소의 설정 파일에 고정합니다.
B. 같은 구성에 Grafana도 설치합니다. 눈으로 지표를 보기 쉽지만 메모리를 더 씁니다.
C. 버전은 고정하지 않고 설치 시점의 최신을 씁니다.
X. Other (please specify)

[Answer]: A. 지표 확인은 Prometheus 자체 웹 화면을 씁니다.

## Q5. [운영] 평가 기간 동안 기록 보존은 로컬에서 어떻게 지킬까요? (FR8.3)

장애 기록과 감사 기록은 평가 기간 동안 삭제하면 안 됩니다. 그런데 kind 클러스터는 지우고 다시 만들기 쉽고, 그러면 클러스터 안의 PostgreSQL 데이터도 사라집니다.

A. PostgreSQL 데이터 폴더를 kind 노드의 호스트 폴더 마운트에 두어 클러스터를 다시 만들어도 남게 하고, 정해진 주기로 pg_dump 백업도 호스트에 저장합니다.
B. 호스트 마운트 없이 pg_dump 백업만 주기적으로 호스트에 저장하고, 클러스터를 다시 만들면 백업에서 복원합니다.
C. 평가 기간에는 클러스터를 지우지 않기로 하고 별도 보존 장치는 두지 않습니다.
X. Other (please specify)

[Answer]: B와 C를 함께 적용합니다. 평가 기간에는 클러스터를 지우지 않는 것을 원칙으로 하고, pg_dump 백업을 정해진 주기로 호스트에 저장합니다. 백업에서 복원이 되는지 U0에서 한 번 확인합니다. A의 호스트 폴더 마운트는 Windows와 WSL2 환경에서 PostgreSQL 데이터 폴더의 권한과 속도 문제가 생길 수 있어 쓰지 않습니다.

## Q6. [보안] 실행 서비스를 "클러스터 안에서만" 접근하게 하는 것을 로컬에서도 강제할까요? (계약 C3, 검토 R-07)

실행 서비스 엔드포인트는 클러스터 내부에서만 접근할 수 있어야 합니다. 그런데 kind의 기본 네트워크(kindnet)는 NetworkPolicy(어떤 Pod가 어떤 Pod에 접근할 수 있는지 막는 규칙)를 강제하지 않습니다. 강제하려면 Calico나 Cilium 같은 네트워크 도구를 설치해야 하고 메모리를 씁니다.

A. 로컬은 kindnet을 그대로 쓰고, 실행 서비스를 ClusterIP(클러스터 안에서만 보이는 주소)로만 노출합니다. NetworkPolicy는 EKS에서 강제하고, 로컬에서는 강제되지 않는다는 한계를 문서에 적습니다.
B. 로컬에서도 NetworkPolicy를 강제하는 네트워크 도구를 설치합니다. 안전 동작을 로컬에서 시험할 수 있지만 메모리를 더 쓰고 U0 작업이 늘어납니다.
X. Other (please specify)

[Answer]: A. 추가로 실행 서비스는 요청의 공유 토큰(Kubernetes Secret에 저장)을 확인합니다. 로컬에서는 NetworkPolicy가 강제되지 않는 한계를 이 토큰과 Decision 재확인으로 보완한다고 문서에 적어 주세요.

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
