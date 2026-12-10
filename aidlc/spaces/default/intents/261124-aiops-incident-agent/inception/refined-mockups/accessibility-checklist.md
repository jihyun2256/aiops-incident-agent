# Accessibility Checklist

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (NFR10: 상태는 색만으로 구분하지 않고 글자 라벨을 함께 씀)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/ideation/rough-mockups/wireframes.md` (표기 방식과 접근성 메모)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/ideation/rough-mockups/user-flow.md`
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/user-stories/stories.md` (AC4.1.3, AC8.5.1)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/refined-mockups/mockups.md`, `interaction-spec.md`
- `refined-mockups-questions.md` Q5: 접근성은 NFR10 항목만 간단히 정리합니다. [Q5]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위

화면이 Slack 메시지와 모달뿐이라 WCAG 항목 대부분(키보드 이동, 초점 관리, 대비, 화면 읽기 구조)을 Slack이 처리합니다. 이 체크리스트는 요구사항(NFR10)에 있는 항목, 곧 색에만 의존하지 않는 글자 라벨과 그래프의 대체 표만 다룹니다. WCAG 2.1 AA 항목별 점검은 하지 않았습니다. [Q5]

## 체크리스트

| 번호 | 항목 | 확인 방법 | 근거 | 화면 |
|------|------|-----------|------|------|
| A1 | 상태와 판정은 색이나 아이콘만이 아니라 글자 라벨(`[승인 대기]`, `[통과]`, `[미달]`, `[보류(표본 부족)]` 등)로 표시한다 | 모든 상태 화면의 첫 줄과 회차 요약의 기준별 판정에 글자 라벨이 있는지 눈으로 확인 | NFR10, AC4.1.3 | M1~M13 |
| A2 | 신뢰도는 숫자와 `%`로 표시하고 색으로만 높고 낮음을 구분하지 않는다 | M2, M3에서 숫자 확인. 낮은 신뢰도는 `[낮은 신뢰도]` 글자 경고 | NFR10 | M2, M3, M6 |
| A3 | 입력 오류는 색이 아니라 글자(`[입력 오류]`와 허용 범위 문구)로 입력 칸 아래에 표시한다 | M6에서 범위 밖 값을 입력해 확인 | NFR10 | M6 |
| A4 | 버튼은 글자가 있는 라벨을 쓰고 아이콘만 쓰지 않는다 | 모든 버튼 글자 확인 | NFR10 | M2~M12 |
| A5 | 회차 보고서의 그래프마다 같은 내용의 표를 함께 둔다 | 보고서의 그래프 3개 옆에 표가 있는지 확인 | NFR10, AC8.5.1 | M13 |
| A6 | 그래프 이미지에 대체 글자(제목과 한 줄 설명)를 붙이고, 범례는 색이 아니라 글자 라벨을 쓴다 | 보고서 Markdown의 이미지 대체 글자와 범례 확인 | NFR10 | M13 |

## 점검 시점

- A1~A4: 화면 구현 후 Slack 데스크톱과 모바일에서 한 번씩 눈으로 확인합니다. [Q6] [assumption]
- A5, A6: 첫 회차 보고서를 만들 때 확인합니다.

## 범위 밖 (Slack 제공 또는 점검하지 않음)

- 키보드 이동, 초점 순서, 모달의 초점 가두기와 Esc 닫기는 Slack이 제공하는 동작을 그대로 씁니다. [assumption]
- 화면 읽기 프로그램과의 호환, 글자 대비, 확대 시 레이아웃은 Slack 테마를 따르며 이 프로젝트에서 따로 점검하지 않습니다. [assumption]

## Assumptions & Open Questions

- 접근성 범위를 NFR10 항목으로 좁힌 것은 사람의 결정이며, 포트폴리오 단계 이후 사용자가 늘면 WCAG 2.1 AA 점검을 다시 정합니다. [Q5]
- Slack이 제공하는 키보드 이동과 화면 읽기 지원이 충분한지는 확인하지 않았습니다. [assumption]
