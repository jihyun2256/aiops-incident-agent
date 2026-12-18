# NFR Requirements Questions: u1-thin-slice

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (NFR1~NFR11). 번호는 `NFR<n>`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (C1~C8, 경계의 제한 시간과 재시도)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-spec.md`와 `rules.md` (BR 규칙)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/` (U0가 U1로 넘긴 항목: NFR6.5 전체 메모리 기준, NFR2.1 DB 계정, NFR2.2 공유 토큰, NFR7.6 Secret 제한, 열린 질문 C6 인증)
- `config/versions.yaml`, `.github/workflows/ci.yml`, `pyproject.toml` (고정한 도구 버전, CI의 Python 3.12)
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

이 질문들은 앞 단계가 U1로 넘긴 항목과 U1의 측정 가능한 목표 중 사람이 정해야 하는 것만 묻습니다. 이미 정해진 값(시간 제한 20초, 5초, 10초, 건당 비용 상한 0.5달러, 커버리지 80% 하한, UTC, 비밀 값 처리 등)은 묻지 않고 요구사항 문서에 옮깁니다. 권장 답은 각 질문의 첫 선택지입니다.

## Q1. [운영] 에이전트와 실행 서비스를 더한 전체 메모리 통과 기준

U0은 에이전트와 실행 서비스를 뺀 환경의 사용량 기준을 5GB 이하로 정했고(NFR6.1), 전체 사용량의 기준은 U1에서 정하기로 넘겼습니다(NFR6.5). U0 측정에서 유휴 최대 2.1GB, 시나리오 (a) 주입 중 최대 2.4GB였습니다. WSL2 메모리 상한은 8GB입니다. 에이전트와 실행 서비스, 분석 중 LLM 호출 버퍼가 더해집니다.

- A. 전체 사용량 VmmemWSL을 5GB 이하로 유지한다 (권장). 요구사항 NFR6의 값을 그대로 쓰며, 현재 최대 2.4GB라 에이전트와 실행 서비스에 약 2.5GB의 여유가 있다. 유휴와 시나리오 (a) 주입 중 두 번 잰다.
- B. 전체 사용량 6GB 이하로 완화한다. 8GB 상한에서 2GB를 호스트 몫으로 남긴다.
- X. Other (please specify)

[Answer]: A. 전체 사용량 VmmemWSL을 5GB 이하로 유지한다.

## Q2. [운영] 알림 도착 10초 기준을 대상 앱 알림에 적용할지

U0의 알림 경로 점검(테스트 알림)에는 "알림 발생부터 웹훅 도착까지 10초 이내"가 기준입니다(5회 모두 통과). 대상 앱 알림은 6초(12월 16일)와 15초(12월 18일) 두 번만 측정했고, 15초의 원인은 추정만 있습니다(WSL 재시작 직후, Prometheus 재시작, 수신 기록 지연). 전체 목표는 알림 후 분석이 Slack에 도착하기까지 1분 이내이며 20건 중 90%입니다(NFR1). 웹훅 도착에 10초를 쓰면 수집(병렬 최대 10초)과 LLM(20초, 재시도 조건부)과 Slack 게시(5초)에 약 50초가 남습니다.

- A. 목표로 둔다 (권장). 대상 앱 알림도 웹훅 도착 10초 이내를 목표로 하고, U1이 도착 지연을 저장소에 기록해 평가 회차(U5)가 비율을 보고서에 적는다. 통과 판정 기준은 아니다. 원인을 모르는 한 번의 15초로 기준을 걸지 않고, 첫 회차 결과를 보고 U5에서 통과 기준으로 올릴지 정한다.
- B. 통과 기준으로 둔다. 평가 회차 알림의 90%가 10초 이내여야 한다.
- C. 적용하지 않는다. 1분 목표(NFR1)만 둔다.
- X. Other (please specify)

[Answer]: A. 목표로 둔다. 도착 지연을 저장소에 기록하고 U5 보고서가 비율을 적는다. 통과 기준은 아니다.

## Q3. [보안] 공유 토큰의 전달 방식과 알림 웹훅 인증

실행 서비스가 요청의 공유 토큰(Kubernetes Secret)을 확인한다는 것은 정해졌습니다(NFR2.2, BR5.5). 정해지지 않은 것은 두 가지입니다. 하나는 토큰의 전달 방식입니다. 다른 하나는 알림 웹훅(C6)에도 호출자 인증을 둘지입니다. 로컬은 NetworkPolicy가 없어 같은 클러스터의 다른 Pod가 가짜 알림을 보낼 수 있고, U1에는 건당 비용 상한(U2)이 아직 없어 가짜 알림마다 LLM 호출 비용이 생깁니다.

- A. 토큰 전달은 `Authorization: Bearer` 헤더로 하고(32바이트 무작위 값, 교체는 수동), 알림 웹훅에도 같은 방식의 별도 토큰(알림 전용)을 쓴다 (권장). Alertmanager의 웹훅 설정에서 토큰 파일을 읽게 한다. U0의 Alertmanager 설정과 Secret이 바뀌므로 U1 Infrastructure Design에서 반영한다. 토큰이 없거나 틀리면 401로 답하고 감사 기록에 남긴다.
- B. 실행 서비스 요청에만 토큰을 쓰고 알림 웹훅은 인증 없이 둔다. 로컬 한계로 받아들이며 U2의 비용 상한이 생기기 전까지 가짜 알림의 비용은 사람이 지켜본다.
- X. Other (please specify)

[Answer]: A. Bearer 토큰(32바이트 무작위, 수동 교체)을 실행 서비스 요청과 알림 웹훅에 각각 별도로 쓴다. 조건: 토큰 값이 저장소에 들어가지 않도록 secrets.env와 Secret으로만 다룬다.

## Q4. [보안] 승인된 조치만 실행한다는 제약을 저장소 수준에서도 강제할지

규칙 BR5.15는 "[승인 대기]를 [실행 중]으로 바꾸는 전환과 ExecutionRequest, ExecutionResult 기록은 실행 서비스만 한다"고 정했습니다. 코드 경로만 나누면 에이전트의 DB 계정이 유출되거나 에이전트에 버그가 있을 때 에이전트가 직접 상태를 바꿀 수 있습니다. 저장소 쪽에서 막으려면 계정별 테이블 권한에 더해 "이 상태 전환은 실행 서비스 계정만 가능"을 DB 규칙(트리거 등)으로 걸어야 하며 U1이 조금 더 커집니다. 계정 셋(에이전트, 실행 서비스, 평가 도구)은 U1이 만들기로 U0가 넘겼습니다(NFR2.1).

- A. 저장소 수준에서도 강제한다 (권장). 테이블 권한(에이전트는 ExecutionRequest와 ExecutionResult 쓰기 불가, 실행 서비스는 Decision 읽기만)에 더해 T5, T6, T6a 전환과 closeReason의 manual_reset은 지정한 계정만 쓸 수 있게 DB 규칙으로 막는다. 하드 제약 세 가지의 시나리오 테스트에 이 규칙이 포함된다.
- B. 테이블 권한까지만 둔다. 상태 전환의 호출자 제한은 코드 경로로만 나누고, 에이전트 계정이 유출될 위험은 1인 로컬 환경에서 받아들인다.
- X. Other (please specify)

[Answer]: A. 저장소 수준에서도 강제한다. 조건: 어떤 방식(트리거, 역할 권한 등)으로 막을지는 NFR Design에서 정하고, 에이전트 계정으로 직접 전환을 시도하면 실패하는 테스트를 넣는다.

## Q5. [개발자] 원인 분석에 쓰는 LLM 모델

U0의 설정 파일이 고정한 기본 모델은 `us.anthropic.claude-haiku-4-5-20251001-v1:0`(us-east-1, 교차 리전 추론 프로필)이고, U0의 Bedrock 호출 확인도 이 모델로 통과했습니다. 분석에는 20초 제한과 알림 후 1분 목표, 평가 기준 상위 1개 정답률 70%가 걸려 있습니다. 모델은 `config/versions.yaml`의 한 줄로 바꿀 수 있고 비용 단가는 모델마다 다릅니다.

- A. U0의 기본 모델(Claude Haiku 4.5)을 쓴다 (권장). 빠르고 싸며 20초 제한에 여유가 있다. 정확도 목표를 못 채우면 첫 회차(U5) 결과를 보고 모델을 올린다.
- B. 더 큰 모델(Claude Sonnet 계열)을 쓴다. 정확도에 유리하지만 응답이 느려 20초 제한에 걸릴 수 있고 건당 비용이 늘어 U1에는 비용 상한이 없다.
- X. Other (please specify)

[Answer]: A. U0의 기본 모델(Claude Haiku 4.5)을 쓴다.

## Q6. [운영] 분석 도착 시간과 동작 지표를 어디에 남길지

NFR1은 평가 회차 20건 중 90%가 알림 후 1분 이내에 분석이 Slack에 도착하는 것을 요구하고 이 비율을 보고서에 기록하라고 합니다. 평가 도구(U5)는 장애 기록 저장소의 조회 전용 뷰만 읽습니다. 그래서 알림 발생 시각, 웹훅 도착 시각, 분석 완료와 Slack 게시 시각을 저장소에 남겨야 합니다. 이와 별도로 서비스의 동작 지표(분석 시간, 거부된 승인 건수, 실행 결과)를 Prometheus가 수집하게 하려면 U0의 수집 대상 설정을 바꾸고 메모리를 조금 더 씁니다.

- A. 도착 시각은 저장소에 기록하고(AuditEntry와 기존 엔티티의 시각으로 계산), 동작 지표는 각 서비스의 `/metrics`로 내보내 Prometheus가 수집한다 (권장). 거부 건수와 실행 결과를 대시보드 없이도 Prometheus 화면에서 확인할 수 있다. 수집 대상 추가는 U1 Infrastructure Design에서 반영한다.
- B. 도착 시각만 저장소에 기록하고 `/metrics`는 만들지 않는다. 동작은 구조화 로그와 감사 기록으로 확인한다. 메모리와 설정 변경이 적다.
- X. Other (please specify)

[Answer]: A. 도착 시각은 저장소에 기록하고 동작 지표는 각 서비스의 /metrics로 내보내 Prometheus가 수집한다.

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
