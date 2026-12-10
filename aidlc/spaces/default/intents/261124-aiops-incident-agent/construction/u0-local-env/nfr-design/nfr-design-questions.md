# NFR Design Questions: U0 로컬 환경과 위험 확인

U0은 서비스 코드가 없는 환경 준비 Unit이라 이 단계에서는 `security-design.md`와 `traceability.json`만 만듭니다(성능, 확장성, 안정성, 관측성 설계 문서와 논리 구성 요소 문서는 서비스 Unit에서 다룹니다). NFR Requirements에서 정한 요구사항(NFR1.1~NFR11.2)을 환경이 어떻게 지킬지 설계합니다. 메모리 측정, 백업과 복원 확인, 환경 재생성, CI도 이 문서에서 설계로 다루며, 구현 코드는 만들지 않습니다.

**Mode:** chat

## Q1. [개발] 비밀 값을 만드는 스크립트는 값을 어디서 읽을까요? (NFR7.1, NFR7.4)

비밀 값(Slack 토큰, Bedrock 자격 증명, DB 비밀번호, 실행 서비스 공유 토큰)을 Kubernetes Secret으로 만드는 스크립트가 필요합니다. 값이 저장소에 들어가면 안 되고(NFR7.1), 화면과 로그에 출력되면 안 됩니다(NFR7.4).

A. 저장소 밖의 파일(예: 사용자 홈 아래 `~/.aiops/secrets.env`)과 환경 변수에서 읽습니다. 환경 변수가 있으면 우선합니다. 파일은 소유자만 읽을 수 있게 권한을 줍니다.
B. 저장소 안의 `.env.local` 파일에서 읽고 `.gitignore`로 제외합니다. 위치가 가깝지만 실수로 커밋할 위험이 큽니다(push protection이 마지막 방어선).
C. 실행할 때마다 프롬프트로 입력받습니다. 파일에 값이 남지 않지만 환경을 다시 만들 때마다 입력해야 합니다.
X. Other (please specify)

[Answer]: A. 비밀 값 파일은 WSL 홈 폴더(예: ~/.aiops/secrets.env, 리눅스 파일 시스템)에 두고 chmod 600으로 소유자만 읽게 합니다. Windows 드라이브(/mnt/c) 아래에는 두지 않습니다. 권한 설정이 적용되지 않을 수 있기 때문입니다.

## Q2. [보안] Kubernetes 권한(RBAC)은 어떻게 나눌까요? (NFR7.6, NFR2.3)

DB 자격 증명과 공유 토큰 Secret은 해당 서비스만 읽어야 합니다. 로컬에는 NetworkPolicy가 없어 이 구분이 다른 Pod의 DB 접근을 막는 핵심입니다.

A. 서비스마다 전용 ServiceAccount를 둡니다(에이전트, 실행 서비스, 평가 도구). 각 ServiceAccount는 이름으로 지정한 자기 Secret만 읽을 수 있는 Role을 갖습니다. PostgreSQL 관리자 Secret은 어떤 서비스 ServiceAccount에도 연결하지 않고, 백업 같은 관리 작업은 사람이 자기 kubeconfig로 실행합니다.
B. A와 같되 평가 도구와 관리자 작업용 ServiceAccount는 해당 Unit(U5)을 만들 때 만듭니다. U0은 에이전트와 실행 서비스용만 만듭니다.
X. Other (please specify)

[Answer]: A.

## Q3. [운영] pg_dump 백업은 어디서 돌릴까요? (NFR8.1)

백업은 호스트(Windows)에 저장하고 하루 한 번과 평가 회차 시작 직전, 종료 직후에 합니다. 호스트 폴더 마운트는 쓰지 않기로 했습니다. 백업을 돌리는 위치에 따라 관리자 비밀번호를 누가 읽는지가 달라집니다.

A. 호스트(WSL의 cron 또는 Windows 작업 스케줄러)에서 사람의 kubeconfig로 클러스터의 PostgreSQL Pod에 접속해 pg_dump를 실행하고 결과를 호스트 폴더에 저장합니다. 관리자 Secret은 서비스 Pod에 연결되지 않습니다. 평가 회차 전후 백업은 평가 도구를 시작하고 끝낼 때 호스트에서 같은 스크립트를 부릅니다.
B. 클러스터 안에서 CronJob이 pg_dump를 실행합니다. 결과를 호스트로 가져오는 단계가 따로 필요하고 관리자 Secret을 읽는 ServiceAccount가 하나 더 생깁니다.
X. Other (please specify)

[Answer]: A. 백업 스크립트는 호스트(WSL)에서 사람의 kubeconfig로 실행합니다. WSL에서 cron이 기본으로 동작하지 않고 PC가 꺼져 있으면 예약 실행이 되지 않으므로, 평가 회차 전후 실행을 기본으로 하고 시간 주기 백업은 선택 사항으로 둡니다.

## Q4. [개발] 환경을 지우고 다시 만드는 "한 명령"은 어떤 형태로 둘까요? (NFR11.1)

클러스터를 지우고 한 명령으로 다시 만들어 모든 Pod가 정상이 되는지 확인해야 합니다. 개발 환경은 Windows이고 kind는 WSL2 안에서 돕니다.

A. WSL의 bash 스크립트 한 벌(`up`과 `down`)로 둡니다. 도구 버전은 저장소의 설정 파일에서 읽습니다. Windows에는 make가 기본으로 없어서 추가 설치가 필요 없습니다.
B. Makefile로 둡니다. 대상 이름이 정돈되지만 WSL에 make가 있어야 합니다.
X. Other (please specify)

[Answer]: A. 저장소가 Windows 드라이브(C:\aiops)에 있으므로, .gitattributes에 셸 스크립트(*.sh)의 줄바꿈을 LF로 고정하는 규칙을 넣어 CRLF 변환으로 WSL 실행이 실패하는 것을 막습니다.

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
