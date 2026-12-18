# Performance Design: u1-thin-slice

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/performance-requirements.md` (NFR1.1~NFR1.3, NFR4.1, NFR4.2, NFR5.1, NFR6.1, NFR6.2). 번호는 `NFRx.y`로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/scalability-requirements.md`, `reliability-requirements.md`, `observability-requirements.md`, `security-requirements.md`, `tech-stack-decisions.md`
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-spec.md`와 `rules.md` (BR3.3, BR5.16, BR8.1 등)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (제한 시간과 재시도 표, C3, C7, C8)
- `nfr-design-questions.md` Q1~Q3
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 1. 실행 모델 (NFR4.2)

- 에이전트와 실행 서비스는 각각 Python 3.12의 `asyncio` 프로세스 하나다(uvicorn 한 개 워커). 입출력 대기가 대부분이라 한 프로세스의 이벤트 루프로 충분하다. 동기 라이브러리(쿠버네티스 클라이언트, boto3)는 스레드 풀(최대 4개)에서 실행해 이벤트 루프를 막지 않는다.
- 요청 처리는 "받자마자 응답하고 이어서 처리"를 따른다. Slack 상호작용은 `ack()`를 3초 안에 부르고 실제 처리는 백그라운드 작업으로 넘긴다. 알림 웹훅은 장애를 저장한 뒤 202로 답하고 분석은 대기열로 넘긴다. 실행 서비스는 검사와 상태 전환 저장을 끝낸 뒤 202로 답하고 롤백 적용과 관찰은 응답 뒤에 이어서 한다.

## 2. 1분 시간 예산 (NFR1.1, NFR1.3)

알림 발생(`startsAt`)부터 분석 제안이 Slack에 올라오기까지의 1분 예산을 아래처럼 나눈다. 값은 설정 파일에 두고 코드에 박지 않는다.

| 단계 | 목표 | 제한 | 비고 |
|------|------|------|------|
| 알림이 웹훅에 도착 | 10초(목표) | - | Alertmanager `group_wait` 5초 포함. 통과 기준 아님 (NFR1.2) |
| 장애 생성과 대기열 저장 | 1초 이내 | 질의 5초 | 한 트랜잭션 |
| 수집(지표, 로그, 배포 이력) | 병렬 | 소스별 10초 | 가장 느린 소스가 단계 시간을 정한다 |
| LLM 호출 | - | 20초 | 구조 오류일 때만 한 번 더. 알림 후 1분 목표 안에 20초가 남아 있을 때만 (BR3.3) |
| Slack 게시 | - | 5초, 재시도 1회 | 실패해도 장애 처리는 계속 (BR4.6) |

- 정상 경로의 합은 웹훅 10초 + 수집 10초 + LLM 20초 + 게시 5초 = 45초이고 15초가 남는다. 재시도가 겹치거나 대기열에서 기다리면 1분을 넘을 수 있으며, 그 경우 분석을 중단하지 않고 지연으로 기록한다(NFR1.1의 90% 집계가 이를 센다).
- 남은 시간 판단: 분석 시작 시각(`queuedAt`이 아니라 알림의 `startsAt`)을 기준으로, LLM 재시도는 `startsAt + 60초 - 지금 >= 20초`일 때만 한다. 시각은 DB의 `now()` 기준(UTC)이다.

## 3. 제한 시간과 재시도 (NFR4.1)

| 호출 | 제한 | 재시도 | 재시도 간격 |
|------|------|--------|--------------|
| LLM(Bedrock Converse) | 20초 | 구조 오류일 때만 1회(시간 예산이 남을 때) | 없음 |
| Slack | 5초 | 1회 | 0.5초 |
| 쿠버네티스 API 조회 | 10초 | 최대 2번 더 | 0.5초, 1초(지터 ±20%) |
| 쿠버네티스 API 변경(patch) | 10초 | 같은 값으로 최대 2번 더(멱등) | 0.5초, 1초(지터 ±20%) |
| 지표, 로그, 배포 이력 소스 조회 | 소스별 10초 | 없음 | - |
| 에이전트에서 실행 서비스로의 요청 | 10초 | 같은 Decision ID로 최대 2번 더 | 1초, 2초(지터 ±20%) |
| 저장소 연결 | 5초(임시) | 연결 풀이 대기열에서 5초까지 기다림 | - |
| 저장소 질의 | 5초(`statement_timeout`, 임시) | 읽기 전용 질의만 1번 더 | 0.5초 |

- 재시도는 지터를 넣어 같은 시각에 몰리지 않게 한다. 4xx 응답, 인증 오류, 검증 오류는 재시도하지 않는다. 변경 호출은 멱등한 것만 재시도한다.
- 저장소의 5초 값은 임시이며 `NFR4.1`의 열린 질문에 있다. `connect_timeout=5`, `statement_timeout=5000`, `idle_in_transaction_session_timeout=10000`(밀리초)을 연결 설정으로 둔다.
- 시간을 넘긴 호출은 그 기능만 실패이고 다른 장애 처리는 계속한다(NFR3.2). 시간 제한은 `asyncio`의 호출별 제한과 클라이언트의 제한을 함께 쓴다(둘 중 하나가 빠져도 걸린다).

## 4. 자원 풀과 캐시 (NFR6.2)

- 저장소 연결: psycopg 3의 풀. 에이전트 최대 5개와 최소 1개, 실행 서비스 최대 3개와 최소 1개. 풀에서 연결을 얻는 대기는 5초다. 읽기 전용 질의가 연결을 오래 쥐지 않게 질의마다 연결을 돌려준다.
- 캐시는 쓰지 않는다. 예외는 승인자 허용 목록(1초, 보안 설계 2절)과 한 번의 분석 안에서 쓰는 배포 이력 스냅샷(분석이 끝나면 버림)뿐이다. 저장소가 원본이며 오래된 값을 쓰는 캐시는 승인 판단에 쓰지 않는다.
- Pod 자원(첫 값): 에이전트 CPU 요청 50m와 한도 500m, 메모리 요청 256Mi와 한도 512Mi. 실행 서비스 CPU 요청 25m와 한도 250m, 메모리 요청 96Mi와 한도 192Mi. 측정 뒤 조정한다. [assumption]
- 로그와 지표 조회 질의는 시간 범위를 알림 발생 15분 전부터로 제한하고, 로그는 최대 200줄(줄당 1000자)로 잘라 낸다(BR2.3). 지표는 집계된 값만 가져온다.

## 5. 전체 메모리 측정 (NFR6.1)

- U0의 `scripts/measure-memory.ps1`을 그대로 쓰고 같은 절차를 따른다. (1) 모든 Pod가 뜨고 10분 안정된 뒤 유휴 값, (2) 시나리오 (a)를 주입해 알림, 분석, 승인, 실행, 복구 확인까지 한 번 도는 동안의 최대값. 둘 다 VmmemWSL 5GB 이하여야 통과이며 Windows 전체 메모리 여유도 함께 기록한다. U1의 확인 기록 문서에 남긴다.
- 5GB를 넘으면 에이전트의 메모리 한도와 동시 분석 수를 줄이거나 관측 보존을 낮추고 NFR6.1을 다시 협의한다.

## 6. 비용 기록 (NFR5.1)

- LlmGateway가 호출마다 LlmCallLog를 남긴다. 비용은 Bedrock 응답의 입력 토큰 수와 출력 토큰 수에 설정 파일의 모델별 단가를 곱해 고정 소수점으로 계산한다. 단가가 설정에 없으면 비용을 "알 수 없음"으로 저장한다(0으로 채우지 않는다).
- U1에는 건당 상한을 두지 않는다(U2). U2 이전의 비용 노출은 분석 동시 3건, 대기열 10건(scalability-design.md), 알림 웹훅 토큰(security-design.md)으로 제한된다.

## Assumptions & Open Questions

- [assumption] 스레드 풀 크기 4, 재시도 간격, 지터 비율, Pod CPU 값은 제가 정한 첫 값입니다.
- 저장소 연결과 질의 5초는 임시 값입니다(NFR4.1의 열린 질문).
- 대상 앱 알림의 10초 기준을 통과 기준으로 올릴지는 U5 첫 회차 뒤에 정합니다.
