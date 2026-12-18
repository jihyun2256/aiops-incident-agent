# Reliability Requirements: u1-thin-slice

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (NFR3, NFR8). 번호는 `NFR<n>`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-spec.md`와 `rules.md` (BR5.13, BR5.14, BR7.4, BR7.7, BR6.7)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (C1 재시작 처리 표, C8 저장소 변경 감지)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/tech-stack-decisions.md` (NFR8.1 백업)
- `nfr-requirements-questions.md` Q1~Q6
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 요구사항

| ID | 상위 | 요구사항 | 대상 |
|----|------|----------|------|
| NFR3.1 | NFR3 | 승인 확인, 권한 확인, 상태 재확인, 외부 서비스(Slack, LLM, 클러스터 API, 저장소)의 응답 중 하나라도 확인되지 않으면 조치를 실행하지 않고 사람에게 알린다. 확인되지 않은 것을 통과한 것으로 보지 않는다. 저장소는 연결 5초와 질의 5초(NFR4.1, 임시 값) 안에 응답하지 않으면 확인되지 않은 것으로 본다. 허용 목록 읽기 실패, 저장소 무응답, 클러스터 API 무응답 각각에 대해 "실행하지 않는다"를 검증하는 테스트를 둔다 (BR5.13). | U1 |
| NFR3.2 | NFR3 | 한 외부 서비스의 실패는 그 기능만 실패로 만든다. Slack 호출 실패는 장애 처리를 멈추지 않고 다음 갱신에서 메시지를 맞추고(BR4.6), LLM 실패는 해당 장애를 [분석 실패]로 만들며(BR3.7), 소스 하나의 수집 실패는 누락 표시로 분석을 계속한다(BR2.2). 한 장애의 실패가 다른 장애의 처리를 막지 않는다. | U1 |
| NFR3.3 | NFR3 | 에이전트와 실행 서비스는 시작 상태와 준비 상태를 확인하는 점검(liveness, readiness)을 가진다. 저장소에 연결할 수 없으면 준비되지 않은 것으로 답한다. 재시작 뒤 60초 안에 준비 상태가 되는 것을 목표로 한다. 알림 발생원은 에이전트가 내려가 있으면 보내기를 재시도한다(Alertmanager의 재전송). [assumption] | U1 |
| NFR8.3 | NFR8 | 장애 기록과 감사 기록은 평가 기간 동안 삭제하지 않는다. 저장소가 원본이며 에이전트나 실행 서비스가 재시작되어도 기록을 잃지 않는다. 승인 처리와 상태 전환은 트랜잭션으로 저장해 중간에 끊겨도 반쪽 기록이 남지 않는다. 재시작 뒤 이어서 처리하는 것은 U3와 U4가 만든다. U1은 시작 때 분석 도중 끊긴(running) 장애를 [분석 실패]로 바꾸고 저장소에서 기다리던(queued) 분석은 queuedAt 순서로 이어서 시작하는 것까지 한다(BR7.7, NFR6.3). 그동안 멈춘 장애는 관리 스크립트로 닫는다(BR7.6). 백업은 U0의 pg_dump 절차(회차 시작 직전과 종료 직후)를 따른다. | U1 |

## 알려진 한계

- 에이전트가 재시작되면 [승인 대기]의 타이머, 열린 복구 감시, 완료되지 않은 ExecutionRequest를 이어서 처리하지 않습니다(U3, U4). 시험 중 재시작이 생기면 멈춘 장애를 `scripts/reset-incidents`로 닫습니다.
- 로컬 환경의 가용성 목표(SLA)는 두지 않습니다. 개인 평가 환경이며 PC가 꺼지면 평가도 멈춥니다.

## Assumptions & Open Questions

- [assumption] 재시작 뒤 60초 이내 준비(NFR3.3)는 제가 정한 첫 값이며 이미지 크기와 저장소 연결 시간에 따라 조정합니다.
- 실행 서비스가 재시작될 때 progress가 "대기"나 "전송"에 남은 ExecutionRequest의 확정은 U3가 만듭니다.
