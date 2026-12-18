# NFR Design Questions: u1-thin-slice

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/` (성능, 보안, 확장성, 안정성, 관측성 요구와 기술 선택. 요구는 `NFRx.y`로 인용)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-spec.md`와 `rules.md` (규칙은 `BRx.y`로 인용)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (C1~C8)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-design/security-design.md` (U0가 U1로 넘긴 항목: Secret 이름, 마이그레이션 방식, 허용 목록 반영)
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

이 질문들은 설계 선택지 중 사람이 정해야 하는 것만 묻습니다. 정하는 것이 정해져 있는 항목(제한 시간, 재시도 횟수, 대기열 한도, 지표 이름, Secret 이름, 로그 형식 등)은 묻지 않고 설계 문서에 적습니다. 권장 답은 각 질문의 첫 선택지입니다.

## Q1. [보안] 저장소 수준에서 전환 권한을 막는 방식

NFR2.4와 NFR2.5는 "에이전트 계정으로 [승인 대기]에서 [실행 중]으로의 전환(T5)과 [실행 실패](T6), 실행 성공 기록(T6a)을 직접 시도하면 실패한다", "manual_reset은 관리용 계정만 쓴다"를 요구하고, 방식은 NFR Design이 정하기로 했습니다. 에이전트 계정은 T1~T4, T7, T8, T9처럼 자기 몫의 전환을 하려면 Incident를 갱신할 수 있어야 하므로 테이블 권한만으로는 T5를 가려낼 수 없습니다. 계정은 에이전트, 실행 서비스, 평가 도구, 관리용 넷입니다. 상태 전환 표와 그 검증 코드는 공유 패키지가 한 벌로 가집니다(C1).

- A. 역할 권한과 트리거 (권장). 계정별 테이블 권한(에이전트는 ExecutionRequest와 ExecutionResult 쓰기 없음, 실행 서비스는 Decision 읽기만, 평가 도구는 조회 뷰만)에 더해, Incident의 갱신 직전에 호출 계정과 (이전 상태, 다음 상태)가 허용 표에 있는지 검사하는 트리거를 둔다. 표에는 "T5, T6, T6a는 실행 서비스 계정만", "closeReason manual_reset은 관리용 계정만"이 들어간다. 전환 표 자체의 검증은 공유 패키지가 한 벌로 유지하고 트리거는 "누가 어떤 전환을 쓰는가"만 막는 두 번째 방어이다. 테스트는 각 계정으로 직접 SQL을 보내 실패를 확인한다.
- B. 전환 전용 저장 함수. 에이전트와 실행 서비스 계정은 Incident를 직접 갱신하지 못하고, 계정마다 허용된 함수(예: 에이전트용 전환 함수, 실행 서비스용 전환 함수)만 호출한다. 가장 강하지만 전환 규칙이 SQL에 한 벌 더 생겨 공유 패키지의 전환 표와 두 곳에서 관리해야 하고 테스트가 늘어난다.
- X. Other (please specify)

[Answer]: A. 역할 권한과 트리거. 조건: (1) 에이전트와 실행 서비스 계정은 트리거와 허용 표를 고치거나 끌 수 없어야 한다(소유자는 관리용 계정, ALTER, DROP, DISABLE TRIGGER 권한 없음, 허용 표는 읽기도 불필요하면 막기). (2) UPDATE뿐 아니라 INSERT로 처음부터 [실행 중] 등 허용되지 않은 상태의 Incident를 만드는 경로와 DELETE도 막는다. (3) 테스트에 "에이전트 계정으로 T5 직접 UPDATE", "허용되지 않은 상태로 INSERT", "트리거 비활성화 시도"를 넣는다.

## Q2. [운영] 승인자 허용 목록이 바뀌었을 때 반영되는 시점

허용 목록은 설정 한 곳이 단일 출처입니다(ADR-010, NFR2.7). 승인 단추를 누를 때(에이전트)와 실행 직전(실행 서비스) 두 곳이 같은 목록을 읽습니다. 목록은 `secrets.env`에서 만든 Kubernetes Secret을 파일로 마운트해 읽습니다. 쿠버네티스는 마운트된 Secret 값의 변경을 Pod에 최대 약 1분 걸려 반영합니다. ADR-010이 "목록 변경이 즉시 반영되는지는 설계 단계에서 정해야 한다"고 남겼습니다.

- A. 확인할 때마다 마운트된 파일을 읽는다 (권장). 읽은 결과를 1초만 보관해 한 번의 승인 처리에서 같은 값을 쓰고, Pod를 다시 시작하지 않아도 Secret이 갱신되면(최대 약 1분) 다음 확인부터 반영된다. 파일을 읽지 못하면 권한 없음이다. 승인 권한을 뺀 사람은 최대 약 1분 뒤부터 막힌다.
- B. 시작할 때만 읽는다. 단순하지만 목록을 바꾸면 에이전트와 실행 서비스를 둘 다 다시 시작해야 하고, 다시 시작하기 전까지는 권한을 뺀 사람도 승인할 수 있다.
- X. Other (please specify)

[Answer]: A. 확인할 때마다 마운트된 파일을 읽는다. 조건: (1) Secret을 subPath 없이 폴더째 마운트해야 갱신이 반영되므로 마운트 방식을 설계에 명시한다. (2) "목록에서 사람을 뺀 뒤 다음 확인부터 거부되는지" 확인하는 절차를 검증 시나리오에 넣는다.

## Q3. [개발자] 장애 기록 저장소 스키마 마이그레이션을 어떻게 실행할지

U0의 보안 설계는 "스키마 마이그레이션은 사람이 호스트에서 관리자 계정으로 실행하는 것을 기본으로 하고, 전용 ServiceAccount와 Job으로 바꿀지는 U1 설계에서 정한다"고 남겼습니다. 관리용 DB 계정의 자격 증명은 어떤 Pod에도 넣지 않는다는 요구(NFR7.2)가 걸려 있고, 배포는 ArgoCD가 `main`을 반영하는 방식입니다.

- A. 사람이 호스트(WSL)에서 `scripts/db-migrate`로 관리용 계정으로 실행한다 (권장). 관리용 자격 증명이 클러스터 안에 생기지 않고, 스키마를 바꾸는 시점을 사람이 정한다. 대신 새 이미지를 반영하기 전에 사람이 스크립트를 먼저 실행해야 하는 순서를 지켜야 하며 이 순서를 문서와 스크립트의 점검(스키마 버전이 맞지 않으면 서비스가 준비 상태가 되지 않음)으로 지킨다. 스크립트는 마이그레이션 파일을 번호순으로 한 번씩만 적용하고 적용한 번호를 저장소에 기록한다.
- B. ArgoCD가 동기화 때 자동으로 도는 마이그레이션 Job(PreSync)으로 한다. 이미지와 스키마가 함께 반영되지만, 스키마를 바꿀 수 있는 DDL 자격 증명이 Secret으로 클러스터 안에 생기고 U0가 정한 "관리용 자격 증명은 Pod에 두지 않는다"와 어긋난다.
- X. Other (please specify)

[Answer]: A. 사람이 호스트에서 scripts/db-migrate로 관리용 계정으로 실행한다. 조건: 트리거 설치도 db-migrate로 하고, 서비스는 스키마 버전이 맞지 않으면 시작하지 않게 한다.

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
