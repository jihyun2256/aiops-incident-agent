## Review

**Verdict:** NOT-READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-10T07:35:49Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/security-requirements.md > 알려진 한계 (첫 항목 "이 보완으로 토큰이 유출되어도 승인된 Decision이 없으면 실행되지 않는다") | 보완책이 하드 제약(NFR2)을 지킨다는 주장이 근거 없이 단정되어 있다. contract-summary.md C2는 에이전트 프로세스에 DB 전체 read-write를 주고, 에이전트는 LLM 입력(로그, 배포 이력)을 다루는 쪽이다. 로컬에는 NetworkPolicy가 없어 다른 Pod도 PostgreSQL에 닿을 수 있다. 이 상태에서 Decision 행을 에이전트 계정이나 다른 Pod가 직접 INSERT할 수 있으면, 실행 서비스의 "Decision 재확인"은 위조된 Decision을 통과시킨다. 공유 토큰은 호출자가 에이전트인지만 보므로 이 경우를 막지 못한다. NFR2.1은 계정을 U1이 만든다고만 하고 Decision 쓰기 권한의 제한이나 출처 검증을 요구하지 않는다. | NFR2.1 또는 NFR2.2에 Decision 행의 출처 보장 요구사항을 추가한다(예: Decision INSERT는 승인 처리 경로의 계정만 가능하고 에이전트 분석 쪽 계정은 Decision 쓰기 불가, 또는 Decision에 Slack 서명 검증 결과를 남기고 실행 서비스가 확인). PostgreSQL 접근도 로컬에서 같은 한계를 갖는다는 점을 "알려진 한계"에 적고, 보완 주장은 위 요구사항이 있을 때만 쓰도록 문구를 고친다. | New |
| R-02 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/tech-stack-decisions.md > 요구사항 NFR6.1, NFR6.2 (및 traceability.json NFR6 "OK") | 상위 NFR6의 "디스크 여유는 약 44.9GB 안에서 동작해야 한다"가 어느 NFR6.x에도 없다. 그런데 traceability.json은 NFR6을 NFR6.1~6.3으로 전부 덮은 "OK"로 적었고 N/A 사유도 없다. PostgreSQL, Loki 보존, kind 노드 이미지, pg_dump 백업(NFR8.1)이 모두 디스크를 쓰는데 상한이 없다. | NFR6에 디스크 사용 상한과 측정 방법을 추가한다(예: Docker Desktop 가상 디스크와 호스트 백업 폴더 합계). 또는 제외하는 이유를 traceability.json에 명시하고 "OK" 대신 부분 충족으로 적는다. | New |
| R-03 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/traceability.json > coverage NFR8 / tech-stack-decisions.md > NFR8.1 | 상위 NFR8의 핵심은 장애 번호, 시각, 결정자, 값으로 조회할 수 있어야 한다는 것과 시각을 하나의 기준 시간대로 저장한다는 것이다. NFR8.1은 보존(FR8.3)과 백업만 다루는데 traceability.json은 NFR8을 "OK"로 표시했다. PostgreSQL 서버와 세션의 시간대 설정은 U0이 만드는 DB에 달려 있어 U0이 완전히 무관하지도 않다. | NFR8의 조회 가능성과 기준 시간대 중 U0 몫(예: DB 시간대 고정)과 U1 몫을 나눠 적고, traceability.json에서 NFR8을 부분 충족과 U1 위임으로 구분해 적는다. | New |
| R-04 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/tech-stack-decisions.md > NFR6.1, NFR6.2 | 5GB 기준의 측정 조건이 정의되지 않았다. 유휴 상태인지, 장애 주입 중인지, 기동 후 몇 분 뒤인지가 없고, VmmemWSL은 페이지 캐시를 포함해 시점에 따라 흔들린다. Windows 전체 여유는 "기록"만 하고 기준값이 없어 8GB 상한이 이 호스트에서 실제로 유지되는지 판정할 수 없다. 5GB를 통과해도 WSL2 8GB 안에서 U1의 에이전트와 실행 서비스가 들어갈 3GB 여유가 있는지는 요구사항에 드러나지 않는다. | 측정 시점과 조건(예: 기동 후 N분 안정, 시나리오 (a) 주입 중 최대값)을 정하고, Windows 여유의 최소 기준을 정한다. U1 이후 합계 상한(예: 8GB 중 U1 포함 N GB)도 한 줄로 남긴다. | New |
| R-05 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/tech-stack-decisions.md > NFR9.1 | U0에는 서비스 코드가 없어 테스트가 0건이면 pytest가 "수집된 테스트 없음"(종료 코드 5)으로 실패한다. 그러면 "U0에서 CI가 PR에서 한 번 통과"하는 확인이 성립하지 않는다. 또한 상위 NFR9의 "전체 커버리지는 PR마다 측정해 표시"와 NFR2의 "시나리오 테스트 통과가 병합 조건"을 CI가 강제하는 장치(필수 상태 검사와 브랜치 보호, 커버리지 표시 단계)를 누가 만드는지 적혀 있지 않다. 그런데 traceability.json은 NFR9를 "OK"로 표시했다. | 최소 스모크 테스트 1건을 요구사항에 넣거나 빈 수집을 허용하는 방식을 명시한다. 브랜치 보호와 필수 검사, 커버리지 측정 단계의 소유 Unit(U0 또는 U1)을 적는다. | New |
| R-06 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/traceability.json > coverage NFR1 (N/A) | NFR1(알림 후 1분 이내 도착)을 U0 N/A로 두었으나, 알림 지연의 일부는 U0이 고르는 Alertmanager와 Prometheus 설정(group_wait, 평가 주기, scrape 간격)이 정한다. Alertmanager 기본 group_wait는 30초라 1분 예산의 절반을 쓸 수 있다. 또 C6 웹훅 필드(serviceName, alertRule, firedAt)에 맞게 알림 규칙이 서비스 라벨을 달아야 하는 것도 U0 몫인데 어디에도 없다. | NFR1은 부분 충족으로 바꾸고, 알림 경로 지연 상한(예: 알림 발생에서 웹훅 전달까지 N초)과 서비스 라벨 규약을 U0 요구사항으로 추가한다. | New |
| R-07 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/security-requirements.md > NFR7.5, NFR2.2 | 접근 제한이 실행 서비스에만 적혀 있다. 에이전트의 알림 웹훅(C6)과 내부 게시 API(C5)는 인증 없이 ClusterIP에 열려 있어, 로컬에서 다른 Pod가 가짜 알림을 보내 장애를 만들고 LLM 비용을 쓰게 할 수 있다(NFR5). 또 토큰이 없거나 틀릴 때의 응답 코드가 정해지지 않았고 C3의 응답 목록에도 없다. | 같은 한계를 웹훅과 내부 API에도 "알려진 한계"로 적고 허용 가능한지 판단한다. NFR2.2에 토큰 누락과 불일치 시 거부(예: 401)와 감사 기록을 검증 가능한 문장으로 넣는다. | New |
| R-08 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/tech-stack-decisions.md > NFR11.1, 기술 선택(LLM), NFR8.1 | (1) NFR11.1 한 ID에 U0의 버전 고정과 U6의 Terraform 검사가 섞여 있고 소유 열이 없다. 상위 NFR11의 us-east-1도 빠졌다. (2) "지우고 다시 만들어도 같은 결과"에 확인 절차가 없다(NFR8.1은 복원을 한 번 확인하는데 이쪽은 없다). (3) pg_dump "정해진 주기"와 복원 성공 기준이 없어 측정할 수 없다. (4) U0의 책임인 Bedrock 호출 확인(us-east-1, Claude)의 통과 기준이 NFR로 없고, Bedrock 자격 증명의 최소 권한도 요구하지 않는다. (5) Loki 로그 조회 방법이 미정이라 FR1.2의 로그 수집에 필요한 U0 선택이 U1로 넘어간다. | 소유 열을 추가하고 NFR11.1을 U0과 U6 몫으로 나눈다. 재생성과 복원 확인 절차 및 통과 기준을 한 줄씩 추가한다. Bedrock 호출 확인 기준(리전, 모델, 성공 판정)과 자격 증명 최소 권한을 요구사항으로 넣는다. 백업 주기는 값을 정하거나 상한 기준만이라도 적는다. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| (없음) | 검증 도구가 제공되지 않음 | 실행하지 않음. 수동 대조로 확인함: security-requirements.md와 tech-stack-decisions.md의 NFR2.1, 2.2, 6.1~6.3, 7.1~7.5, 8.1, 9.1, 11.1이 traceability.json의 "target" 목록과 ID 단위로 일치하고, upstream_ids는 NFR1~NFR11 전부를 포함한다. 불일치는 ID가 아니라 충족 수준 표시(OK)의 과대 주장에 있다. |

### Summary

ID 정합성과 N/A 사유(NFR3, NFR4, NFR5, NFR10)는 대체로 타당하고, U0와 U1/U6의 분담도 NFR2.1, 2.2, 7.3, 7.5에서는 읽힌다. 그러나 NetworkPolicy 보완 주장이 Decision 위조 경로를 막지 못하고, NFR6의 디스크 요구와 측정 조건, NFR8의 조회 요구가 빠졌거나 "OK"로 과대 표시되어 Major 4건이 열려 있어 NOT-READY입니다.
