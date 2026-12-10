# Security Requirements: U0 로컬 환경과 위험 확인

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (NFR2, NFR7). 번호는 `NFR<n>`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (계약 C2, C3). 번호는 `C<n>`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work.md` (U0 정의)
- `nfr-requirements-questions.md` Q1~Q6 [Q1] [Q2] [Q3] [Q4] [Q5] [Q6]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위

U0은 서비스 코드가 없는 환경 준비 Unit이라 인증과 승인 같은 서비스 보안이 아니라, 환경이 비밀 값과 접근을 어떻게 다루는지만 정합니다. 요구사항 ID는 인셉션 NFR ID에 소번호를 붙입니다. 서비스 보안(승인자 권한 확인, 실행 직전 재확인 등)은 U1과 U3에서 다룹니다.

## 요구사항

| ID | 상위 | 요구사항 | 대상 |
|----|------|----------|------|
| NFR7.1 | NFR7 | 비밀 값(Slack 토큰, Bedrock 자격 증명, DB 비밀번호)은 코드와 저장소에 두지 않는다. 클러스터 안의 Kubernetes Secret을 사람이 스크립트로 한 번 만들어 넣고, 값은 커밋하지 않는 환경 변수나 파일에서 읽는다. 저장소에는 값이 빠진 템플릿만 둔다. [Q2] | U0 |
| NFR7.2 | NFR7 | GitHub 저장소의 secret scanning push protection을 켜서 비밀 값 커밋을 push 단계에서 막는다. [Q2] | U0 |
| NFR7.3 | NFR7 | EKS에서는 비밀 값을 AWS Secrets Manager로 주입한다. 이 요구사항은 U6에서 구현하며 U0은 로컬 방식이 EKS 방식으로 바뀔 수 있게 비밀 값 주입 지점을 한 곳으로 모은다. [Q2] [assumption] | U6 (U0은 주입 지점만) |
| NFR7.4 | NFR7 | 비밀 값을 만드는 스크립트는 값을 화면과 로그에 출력하지 않는다. [assumption] | U0 |
| NFR7.5 | NFR7, NFR2 | 실행 서비스는 클러스터 안에서만 보이는 주소(ClusterIP)로만 노출한다. 로컬은 kind 기본 네트워크를 쓰므로 NetworkPolicy는 강제되지 않으며, 이 한계는 아래 "알려진 한계"에 적는다. EKS에서는 NetworkPolicy를 강제한다. [Q6] | U0(노출 방식), U6(EKS) |
| NFR2.1 | NFR2 | U0은 PostgreSQL과 관리자 계정만 만든다. 에이전트(읽기와 쓰기), 실행 서비스(필요한 테이블에만 쓰기), 평가 도구(조회 전용 뷰만 읽기) 계정과 권한은 스키마를 정하는 U1이 만든다. 이렇게 나눈 이유는 실행 권한이 분석 권한과 분리되어야 하기 때문이다(계약 C2, C3). [Q3] | U0(관리자 계정), U1(세 계정) |
| NFR2.2 | NFR2 | 실행 서비스는 요청의 공유 토큰(Kubernetes Secret에 저장)을 확인한다. 실행 서비스 최소판이 U1에서 먼저 만들어지므로 이 조건은 U1 설계에서 계약 C3에 반영하고, U1의 최소판부터 토큰을 확인한다. 토큰이 없거나 틀리면 요청을 거부(401)하고 거부된 시도를 감사 기록에 남긴다. U0은 토큰을 담을 Secret의 자리(템플릿)만 마련한다. [Q6] [assumption] | U1 (U0은 Secret 템플릿) |
| NFR2.3 | NFR2 | 승인 Decision 행의 출처를 보장한다. 에이전트의 DB 계정만 Decision 행을 만들 수 있고(실행 서비스 계정은 Decision을 읽기만 한다), Decision 행에는 승인자의 Slack 사용자 ID와 승인 시각이 들어가며 실행 서비스는 실행 직전에 그 사용자 ID가 허용 목록에 있는지 다시 확인한다. 이 계정 권한은 NFR2.1에서 U1이 만든다. [assumption] | U1 |
| NFR7.6 | NFR7 | DB 자격 증명과 공유 토큰 Secret은 해당 서비스 Pod만 참조하게 제한한다. 주된 통제는 서비스 Pod 명세가 자기 Secret만 참조하는 것이고(에이전트는 자기 DB 계정과 토큰, 실행 서비스는 자기 DB 계정과 토큰, 평가 도구는 읽기 전용 계정), 서비스별 ServiceAccount는 이름이 분리된 보조 통제이다. 이 제한은 NetworkPolicy가 없어도 로컬에서 동작한다. PostgreSQL 관리자 계정의 Secret은 서비스 Pod(에이전트, 실행 서비스, 평가 도구)에 연결하지 않으며, 관리 작업은 사람이 호스트에서 자기 kubeconfig로 한다. 서비스 Pod 명세의 참조는 U0 확인 항목으로 점검한다. [assumption] | U0(Secret 템플릿과 RBAC 규칙 자리), U1 |
| NFR7.7 | NFR7 | Bedrock 호출용 자격 증명은 모델 호출 권한만 갖고 다른 AWS 권한은 갖지 않는다. 비밀 값 스크립트가 만든 자격 증명은 이 권한만 허용한다. [assumption] | U0 |

## 알려진 한계

- **로컬에서 NetworkPolicy가 강제되지 않는다**: kind 기본 네트워크는 어떤 Pod가 어떤 Pod에 접근할 수 있는지 막는 규칙(NetworkPolicy)을 강제하지 않는다. 그래서 같은 클러스터 안의 다른 Pod가 실행 서비스와 PostgreSQL에 네트워크로는 닿을 수 있다. 이 한계는 다음 세 가지로 보완한다. (1) 실행 서비스가 요청의 공유 토큰을 확인한다(NFR2.2). (2) DB 자격 증명과 토큰 Secret은 해당 ServiceAccount만 읽을 수 있어(NFR7.6) 다른 Pod는 DB에 로그인할 수 없고, Decision 행은 에이전트 계정만 만들 수 있다(NFR2.3). (3) 요청을 받은 실행 서비스는 Decision과 승인자 권한을 저장소에서 직접 다시 확인한 뒤에만 실행한다(계약 C3). 토큰이 유출되어도 승인된 Decision이 없으면 실행되지 않는다는 점은 위 (2)와 (3)이 지켜질 때 성립한다. 에이전트나 실행 서비스의 자격 증명이 유출되면 이 보완은 무력해지며, 이 위험은 1인 로컬 환경에서 받아들인다. NetworkPolicy는 EKS에서 강제한다. [Q6] [assumption]
- **알림 웹훅과 내부 게시 API는 로컬에서 인증 없이 열려 있다**: 에이전트의 알림 웹훅(C6)과 한 줄 요약 게시 API(C5)는 ClusterIP로만 노출되지만 호출자 인증이 없어, 로컬에서 다른 Pod가 가짜 알림을 보내 장애를 만들고 LLM 비용을 쓰게 할 수 있다. 1인 로컬 환경에서는 이 위험을 받아들이고, 건당 비용 상한 0.5달러와 10분 중복 분석 방지가 피해를 제한한다. 두 API에도 공유 토큰을 쓸지는 U1(C6)과 U3(C5) 설계에서 정한다. [assumption]
- **공유 토큰의 범위**: 공유 토큰은 호출하는 쪽이 에이전트인지 확인하는 용도이며 승인 권한을 대신하지 않는다. 승인 권한은 Decision과 허용 목록으로만 정해진다. [assumption]

## Assumptions & Open Questions

- 비밀 값 주입 지점을 한 곳으로 모으는 구체 방식(스크립트 이름과 위치)은 U0 구현에서 정합니다. [assumption]
- 공유 토큰의 길이, 교체 주기, 계약 C3에서의 전달 방식(헤더 이름)은 U1 설계에서 정합니다. [assumption]
- 평가 도구 읽기 전용 계정은 조회 전용 뷰(계약 C4) 위에서만 만듭니다. 뷰는 U1이 만듭니다. [Q3]
- 알림 웹훅(C6)과 한 줄 요약 게시 API(C5)는 지금 계약에 호출자 인증이 없습니다. 토큰 누락이나 불일치 때의 응답 코드(401 또는 403)와 이 두 API에도 공유 토큰을 쓸지는 U1(C6)과 U3(C5) 설계에서 정합니다. [assumption]
