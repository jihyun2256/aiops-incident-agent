# Design System Mapping

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/refined-mockups/mockups.md` (화면 M1~M13)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/refined-mockups/interaction-spec.md` (컴포넌트 명세)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/ideation/rough-mockups/wireframes.md`, `user-flow.md`
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/user-stories/stories.md`
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (NFR10, FR5.1)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/practices-discovery/team-practices.md`
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 디자인 시스템

이 프로젝트는 자체 디자인 시스템이나 디자인 토큰을 만들지 않습니다. 화면이 Slack 메시지와 모달뿐이라 Slack이 제공하는 구성 요소와 테마를 그대로 씁니다. 별도 웹 화면이 없어 색, 글꼴, 간격은 Slack이 정합니다. [assumption]

## 컴포넌트 매핑

Slack Block Kit 구성 요소 이름은 구현 때 확인합니다. 아래 대응은 설계 의도입니다. [assumption]

| 이 프로젝트의 구성 | Slack 구성 요소 | 쓰는 화면 |
|--------------------|-----------------|-----------|
| 장애 메시지 제목 줄 | header 또는 굵은 글자 section | M1~M12 |
| 원인, 근거, 추천 조치 본문 | section | M2, M3, M4 |
| 참조한 사례, 누락된 소스 한 줄 | context | M2, M5 |
| 승인, 거절, 자세히 보기, 실제 조치 기록 | actions 안의 button | M2, M3, M4, M7~M12 |
| 상세 보기 | modal (view) | M5 |
| 실행 확인과 값 수정 | modal + 입력 칸(숫자, 선택 목록) | M6 |
| 실제 조치 입력 | modal + 여러 줄 입력 칸 2개 | M10 |
| 단계별 기록 | 스레드 답글 | M7, M9 |
| 승인 재알림 | 스레드 답글에서 승인자 멘션 | M9 |
| 권한 없음, 이미 처리 중, 상태 변경 안내 | 본인에게만 보이는 메시지 (ephemeral) | M6 |
| 회차 종료 요약 | 채널 일반 메시지 한 줄 | M13 |
| 회차 보고서 | Markdown 파일 + 그래프 이미지 (Slack 밖) | M13 |

## 글자 라벨 규칙 (NFR10)

| 라벨 | 쓰는 곳 | 비고 |
|------|---------|------|
| [분석 중] | M1 | |
| [승인 대기] | M2, M3 | |
| [직접 대응 필요] | M4 | 정식 라벨 여부는 설계 단계에서 정함 [assumption] |
| [분석 실패] | M12 | |
| [실행 중] | M7 | |
| [복구 확인] | M7 | |
| [실행 실패] | M7 | |
| [복구 실패] | M8 | |
| [지연 복구] | M8 | 정식 라벨 여부는 설계 단계에서 정함 [assumption] |
| [무응답 만료] | M9 | |
| [거절됨] | M10 | |
| [자동 회복] | M11 | |
| [낮은 신뢰도] | M3, M6 | 경고 표시 |
| [입력 오류] | M6 | 입력 칸 아래 오류 문구 |
| [통과] | M13 | 판정 라벨, 기준을 채움 |
| [미달] | M13 | 판정 라벨, 기준을 채우지 못함 |
| [보류(표본 부족)] | M13 | 판정 라벨, 유효 시도 5회 미만 |

- 모든 상태는 글자 라벨을 항상 함께 쓰고, 색이나 아이콘만으로 구분하지 않습니다. 라벨 앞뒤의 대괄호 표기는 모든 화면에서 같게 씁니다. (NFR10, AC4.1.3)
- 같은 동작은 같은 이름의 버튼을 쓰고 순서도 같게 둡니다. 승인, 거절, 자세히 보기 순서입니다. (Q6)

## 문구 규칙

- 메시지와 모달의 문구는 한국어로 씁니다. 장애 번호, 서비스 이름, 버전 같은 값은 원문 그대로 둡니다. [assumption]
- 원인 유형은 고정 목록(잘못된 배포, 응답 없는 프로세스, 트래픽 급증, 외부 의존 서비스 지연, 기타)의 이름을 그대로 씁니다. (AC3.1.1)
- 실패 문구는 무슨 일이 있었는지와 다음에 할 일을 함께 씁니다("직접 대응 필요").
- 한 줄은 모바일에서 읽히도록 짧게 씁니다. 줄 길이 기준은 구현 때 모바일과 데스크톱에서 확인합니다. [Q6] [assumption]

## 기존 구성 요소와의 일치

기존 이커머스 앱의 디자인 시스템과 연결되는 부분은 없습니다. 이 화면은 운영자용 Slack 메시지이고 쇼핑 화면과 별개입니다. [assumption]

## Assumptions & Open Questions

- Slack Block Kit의 정확한 구성 요소와 글자 수 한도, 본인에게만 보이는 메시지의 지원 범위는 구현 전에 확인합니다. [assumption]
- 메시지 제목을 제목 구조(h1)로 취급하는 것은 의도 수준의 가정이며 Slack이 실제로 이를 어떻게 지원하는지는 구현 때 확인합니다. [assumption]
