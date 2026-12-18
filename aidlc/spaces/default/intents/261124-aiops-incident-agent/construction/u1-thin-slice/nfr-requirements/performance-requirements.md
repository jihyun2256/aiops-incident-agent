# Performance Requirements: u1-thin-slice

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (NFR1, NFR4, NFR5, NFR6). 번호는 `NFR<n>`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-spec.md`와 `rules.md` (BR3.3, BR5.16, BR8.1과 BR1.1, BR4.3의 시각 기록)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (경계의 제한 시간과 재시도 표, C7 ack)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/tech-stack-decisions.md` (NFR1.1, NFR6.1~NFR6.5)
- `nfr-requirements-questions.md` Q1~Q6 [Q1] [Q2] [Q3] [Q4] [Q5] [Q6]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 요구사항

| ID | 상위 | 요구사항 | 대상 |
|----|------|----------|------|
| NFR1.1 | NFR1 | 알림 발생(`startsAt`)부터 분석 제안이 Slack에 처음 올라오기까지 1분 이내를 목표로 한다. 평가 회차 20건 중 90% 이상이 1분 이내여야 하며 이 비율을 회차 보고서에 기록한다. 측정은 `proposal_posted`의 시각에서 `startsAt`을 뺀 값이다. `proposal_posted`가 없는 장애(분석 실패, 대기열 초과, 조치 없음으로 제안이 올라가지 않은 건)는 1분 이내에 도착하지 못한 건으로 세고 분모에 포함한다. 분석을 기다린 장애(NFR6.3의 대기열)도 같은 측정을 따른다. 90%는 가정이며 첫 회차 뒤 조정한다. [assumption] | U1 (집계는 U5) |
| NFR1.2 | NFR1 | 대상 앱 알림도 `startsAt`부터 웹훅 도착까지 10초 이내를 목표로 한다. 통과 판정 기준은 아니다. 지연을 `alert_received`와 `alert_ignored_open_incident`의 시각에서 `startsAt`을 뺀 값으로 기록한다(열린 장애가 있어 무시한 알림도 지연을 잰다). 평가 회차(U5)가 10초 이내 비율을 보고서에 적는다. 첫 회차 결과를 보고 U5에서 통과 기준으로 올릴지 정한다. U0 테스트 알림의 10초 기준(5회 통과)은 그대로다. [Q2] | U1 (집계는 U5) |
| NFR1.3 | NFR1 | 1분 안의 시간 배분은 다음과 같다. 웹훅 도착 10초(목표), 지표와 로그와 배포 이력 수집은 소스별 10초 제한으로 병렬 실행, LLM 호출 20초 제한, Slack 게시 5초 제한(1회 재시도). LLM 재시도는 알림 후 1분 목표 안에 20초가 남아 있을 때만 한다(BR3.3). 합이 1분을 넘는 경우(여러 재시도가 겹칠 때)는 목표를 넘는 것으로 기록하며 분석을 중단하지는 않는다. [assumption] | U1 |
| NFR4.1 | NFR4 | 외부 호출의 제한 시간은 다음과 같다. LLM 20초, Slack 5초(재시도 1회), 쿠버네티스 API 10초(조회는 최대 2번 더, 변경은 같은 값으로 최대 2번 더 보내며 멱등이라 안전), 지표와 로그와 배포 이력 소스 조회 각 10초, 저장소(PostgreSQL) 연결 5초와 질의 5초(둘 다 임시 값), 에이전트에서 실행 서비스로의 요청 10초(같은 Decision ID로 최대 2번 더). 시간을 넘긴 호출은 해당 기능만 실패로 처리하고 다른 장애 처리는 계속한다. 값은 설정 파일에 두고 코드에 박지 않는다 (BR8.1, BR5.16). | U1 |
| NFR4.2 | NFR4 | Slack의 버튼과 모달 이벤트는 3초 안에 요청을 받았다고 응답(ack)하고 실제 처리는 이어서 한다 (C7, BR5.2). 알림 웹훅은 장애 저장을 마친 뒤 202로 답하고 분석은 이어서 한다 (BR1.1, BR1.2). 실행 서비스는 검사와 상태 전환 저장을 마친 뒤 202로 답하고 실행은 이어서 한다 (BR5.10). | U1 |
| NFR5.1 | NFR5 | LLM 호출마다 비용을 LlmCallLog에 기록한다. 단가를 알 수 없으면 "알 수 없음"으로 기록하고 0으로 채우지 않는다. U1에는 건당 상한 0.5달러를 적용하지 않는다(U2가 만든다). U2 이전의 비용 노출은 분석 동시 실행 3건(NFR6.3)과 대기열 상한 10건, 알림 웹훅 토큰(NFR2.3)으로 제한된다. 비용 기록은 평가 도구가 조회 뷰(C4)로 읽어 회차 비용을 집계한다. 월 예산 50달러와 회차당 약 10달러 최대치는 U5가 지킨다. | U1 (상한은 U2, 집계는 U5) |
| NFR6.1 | NFR6 | 에이전트와 실행 서비스를 포함한 전체 사용량은 VmmemWSL 기준 5GB 이하여야 한다. 두 번 잰다. (1) 모든 Pod가 뜨고 10분 안정된 유휴 상태, (2) 시나리오 (a)를 주입해 알림 후 분석, 승인, 실행, 복구 확인까지 한 번 돈 동안의 최대값. 두 값 모두 5GB 이하여야 통과이며, 측정 때 Windows 전체 메모리 여유도 기록한다. 5GB를 넘으면 에이전트 요청 한도를 낮추거나 관측 보존을 줄이고 NFR6.1을 다시 협의한다. U0 측정(유휴 최대 2.1GB, 시나리오 최대 2.4GB)이 기준선이다. [Q1] | U1 |
| NFR6.2 | NFR6 | Pod마다 메모리 요청과 한도를 둔다. 에이전트는 요청 256Mi, 한도 512Mi, 실행 서비스는 요청 96Mi, 한도 192Mi를 첫 값으로 하고 측정 뒤 조정한다. 두 서비스의 합은 U1이 더하는 사용량으로 NFR6.1 안에 든다. [assumption] | U1 |

## Assumptions & Open Questions

- [assumption] 1분 안에 분석이 도착하는 비율 90%는 요구사항이 정한 가정입니다. 첫 회차 뒤 조정합니다.
- [assumption] NFR1.3의 시간 배분은 계약의 제한 시간 표를 더한 것입니다. 모든 재시도가 겹치면 1분을 넘을 수 있고, 그 경우를 오류로 처리하지 않고 지연 기록에 남깁니다.
- 대상 앱 알림에 10초 기준을 통과 기준으로 올릴지는 U5 첫 회차 뒤에 정합니다. 15초(12월 18일)의 원인은 측정하지 않아 추정입니다. [Q2]
- Pod 메모리 요청과 한도(NFR6.2)는 첫 값이며 측정 뒤 조정합니다.
- [assumption] 저장소 연결 5초와 질의 5초(NFR4.1)는 임시 값입니다. 평가 회차 측정과 NFR3.1의 저장소 무응답 테스트 결과를 보고 조정합니다. 사람이 열린 질문으로 남기라고 한 항목입니다.
