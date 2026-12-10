# Interaction Specification

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/refined-mockups/mockups.md` (화면 M1~M13)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/ideation/rough-mockups/wireframes.md`, `user-flow.md` (러프 화면 S1~S8, 흐름 1~5)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/user-stories/stories.md` (스토리 US, 인수 기준 AC)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (FR, NFR)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/practices-discovery/team-practices.md`
- `refined-mockups-questions.md` Q1~Q6 [Q1] [Q2] [Q3] [Q4] [Q5] [Q6]
- 컴포넌트 명세는 `.kiro/knowledge/aidlc-design-agent/component-spec-template.md` 형식을 따릅니다. 화면이 Slack 메시지와 모달뿐이라 반응형과 접근성 항목은 Slack이 제공하는 부분을 따로 적었습니다.

## 장애 메시지 상태 전환

한 장애는 메시지 한 건을 갖고, 상태가 바뀌면 같은 메시지를 수정합니다. (AC4.1.1, AC4.1.2)

| 현재 상태 | 이벤트 | 조건 | 다음 상태 | 버튼 |
|-----------|--------|------|-----------|------|
| (없음) | 알림 수신 | 같은 서비스와 알림 규칙의 열린 장애 없음 | [분석 중] | 없음 |
| [분석 중] | 분석 완료 | 실행할 조치가 있음 | [승인 대기] | 승인, 거절, 자세히 보기 |
| [분석 중] | 분석 완료 | 실행할 조치가 없음 | [직접 대응 필요] | 자세히 보기, 실제 조치 기록 |
| [분석 중] | 분석 실패 또는 비용 상한 | 형식 오류, 시간 초과, 0.5달러 초과 | [분석 실패] | 실제 조치 기록 |
| [승인 대기] | 15분 무응답 | 저장된 전환 시각 기준 | [승인 대기] (스레드 답글) | 그대로 |
| [승인 대기] | 30분 무응답 | 저장된 전환 시각 기준 | [무응답 만료] | 실제 조치 기록 |
| [승인 대기] | 거절 | 허용 목록의 승인자 | [거절됨] | 실제 조치 기록 |
| [승인 대기] | 승인 후 실행 | 상태와 권한 재확인 통과 | [실행 중] | 없음 |
| [승인 대기] | 지표 스스로 정상 | 승인 전 | [자동 회복] | 없음 |
| [실행 중] | 실행 완료, 10분 안에 3분 유지 확인 | 실행 완료 시각 기준 | [복구 확인] | 없음 |
| [실행 중] | 실행 실패 | 첫 조각 | [실행 실패] | 없음 |
| [실행 중] | 실행 실패 | 첫 조각 이후 | [실행 실패] | 실제 조치 기록 |
| [실행 중] | 10분 안에 3분 유지 미확인 | 실행 완료 시각 기준 | [복구 실패] | 실제 조치 기록 |
| [복구 실패] | 지표 스스로 정상, 3분 유지 | 평소 운영, 평가 회차 공통 | [지연 복구] | 없음 |
| [복구 실패] | 실제 조치 기록 저장 | 평소 운영, 평가 회차 공통 | 닫힘 | 없음 |
| [실행 실패] | 지표 정상 범위 3분 유지 또는 기준 상태 복원 스크립트 실행 | 첫 조각 | 닫힘 | 없음 |
| [실행 실패] | 실제 조치 기록 저장 또는 지표 정상 범위 3분 유지 | 첫 조각 이후 | 닫힘 | 없음 |
| [무응답 만료] | 실제 조치 기록 저장 또는 지표 정상 범위 3분 유지 | 평소 운영 | 닫힘 | 없음 |
| [직접 대응 필요] | 실제 조치 기록 저장 또는 지표 정상 범위 3분 유지 | 평소 운영. 시나리오 (d)는 장애 주입 해제도 닫는 조건 | 닫힘 | 없음 |
| [직접 대응 필요] | 허용 목록의 사용자가 상세 보기(M5)에서 `[ 이 조치로 승인 ]` | 후보 조치가 있음 (M3-b) | 실행 확인 모달(M6)이 열림. `[ 실행 ]` 때 장애 상태와 승인자 권한을 다시 확인하고 통과하면 [실행 중] | 없음 |
| [직접 대응 필요] | 허용 목록의 사용자가 상세 보기(M5)에서 `[ 거절 ]` | M3-b | [거절됨], 실제 조치 기록 모달이 열림 | 실제 조치 기록 |
| [직접 대응 필요] | 15분 무응답 | 저장된 [직접 대응 필요] 전환 시각 기준 | [직접 대응 필요] (스레드에 승인자 멘션 답글 한 번) | 그대로 |
| [직접 대응 필요] | 30분 무응답 | 30분 무응답 만료는 적용하지 않음 | 변경 없음 | 그대로 |
| [분석 실패] | 실제 조치 기록 저장 | 평소 운영 | 닫힘 | 없음 |
| [거절됨] | 실제 조치 기록 저장 | 평소 운영 | 닫힘 | 없음 |
| [승인 대기] | 허용 목록 밖 사용자가 승인 또는 거절을 누름 | 권한 없음 | 변경 없음, 본인에게만 안내 | 그대로 |
| [승인 대기] | 누구나 자세히 보기를 누름 | 읽기 전용 | 변경 없음, 모달 열림 | 그대로 |
| [분석 중] | 분석 완료 | 낮은 신뢰도이고 1순위에 조치 없음 | [직접 대응 필요] (후보 3개 펼침) | 자세히 보기, 실제 조치 기록 |

- `[직접 대응 필요]`, `[지연 복구]`는 요구사항 상태 라벨 목록에 없는 표시입니다. [assumption]
- 평가 회차에서 `[무응답 만료]`가 되면 평가 도구가 즉시 무효로 닫고 기준 상태를 복원해 다시 주입합니다. Slack 화면의 변경은 이 문서에서 정하지 않았습니다. (AC2.2.4)
- `[ 거절 ]`은 `[ 승인 ]`과 같이 허용 목록의 사용자만 누를 수 있습니다. 목록에 없는 사용자가 누르면 막고 본인에게만 보이는 안내를 띄웁니다. `[ 자세히 보기 ]`는 읽기 전용이라 누구나 열 수 있습니다. [R-07 사람의 결정]
- 같은 동작의 버튼은 같은 이름을 씁니다. 실제 조치를 남기는 버튼은 모두 "실제 조치 기록"입니다. [R-04 사람의 결정]
- 거절, 분석 실패, 실행 실패, 복구 실패, 무응답 만료에서는 모두 같은 실제 조치 입력 모달을 엽니다. (AC4.4.1)

## 사용자 흐름

| 흐름 | 페르소나 | 단계 | 화면 |
|------|----------|------|------|
| 승인해 복구 | 온콜 엔지니어(P1) | M1 -> M2 -> `[ 승인 ]` -> M6 -> `[ 실행 ]` -> M7 실행 중 -> M7 복구 확인 | M1, M2, M6, M7 |
| 거절하고 직접 대응 | P1 | M2 -> `[ 거절 ]` -> M10 모달 -> `[ 저장 ]` | M2, M10 |
| 분석 실패, 실행 실패 | P1 | M12 또는 M7 실행 실패 -> `[ 실제 조치 기록 ]` -> M10 모달 | M12, M7, M10 |
| 상세 근거 확인 | P1 | M2 -> `[ 자세히 보기 ]` -> M5 -> `[ 이 조치로 승인 ]` 또는 `[ 닫기 ]` | M2, M5, M6 |
| 승인 무응답 | P1 | M2 -> 15분 스레드 답글(M9) -> 30분 `[무응답 만료]` -> `[ 실제 조치 기록 ]` | M2, M9, M10 |
| 평가 회차 종료 | 평가 운영자(P2) | 회차 끝 -> 보고서 파일 생성 -> 채널 한 줄 요약 | M13 |

오류 경로:

| 조건 | 화면 | 복구 |
|------|------|------|
| 허용 범위 밖 값 입력 | M6 입력 칸 아래 오류 문구 | 범위 안의 값으로 고침 |
| `[ 실행 ]` 시점에 상태 변경 | "상태가 변경되었습니다. 최신 메시지를 확인해 주세요" | 최신 메시지에서 다시 결정 |
| 승인 권한 없음 (승인 또는 거절) | 본인에게만 보이는 "실행 권한이 없습니다" | 허용된 승인자에게 요청 |
| 외부 서비스 응답 미확인 | 실행하지 않고 사람에게 알림 | 확인 후 다시 시도 |
| 입력이 빈 실제 조치 모달 | "실제로 수행한 조치를 입력해 주세요" | 입력 후 저장 |

## 컴포넌트 명세

### 장애 메시지

| Field | Value |
|---|---|
| Component | 장애 메시지 |
| Description | 장애 한 건의 현재 상태, 원인, 추천 조치를 보여 주는 Slack 메시지 |
| Category | display |

#### States

| State | Description | Trigger |
|---|---|---|
| analyzing | [분석 중], 버튼 없음 | 알림 수신 |
| awaiting | [승인 대기], 승인 거절 자세히 보기 | 분석 완료 |
| no-action | [직접 대응 필요], 조치 없음 | 시나리오 (d) |
| executing | [실행 중], 승인자와 시각 표시 | 승인 후 실행 |
| recovered | [복구 확인], 복구 시간 표시 | 지표 정상 3분 유지 |
| failed | [분석 실패] [실행 실패] [복구 실패] [무응답 만료], 이유와 직접 대응 안내 | 각 실패 조건 |
| rejected | [거절됨], 거절한 사람과 시각 | 거절 |
| auto-recovered | [자동 회복], 버튼 없음 | 승인 전 정상화 |
| delayed-recovered | [지연 복구], 복구 시간 표시 | 복구 실패 뒤 정상화 |

#### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| incident_id | string | yes | — | 장애 번호(예: INC-0012) |
| status_label | enum | yes | — | 위 상태 라벨 중 하나 |
| top_causes | list | no | — | 원인 후보, 유형, 근거, 신뢰도 |
| recommended_action | object | no | none | 조치 종류, 대상, 추천값 |
| similar_cases | list | no | 빈 목록 | 참조한 사례 ID. 없으면 "참조 사례 0건" |
| missing_sources | list | no | 빈 목록 | 수집에 실패한 소스 |
| pending_since | timestamp | no | — | [승인 대기] 전환 시각(타이머 기준) |

#### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile Slack | 한 줄을 짧게 쓰고 근거는 한 줄만 보여 줌. 버튼은 승인, 거절, 자세히 보기 순서 [Q6] |
| desktop Slack | 같은 구성. 줄바꿈은 Slack이 처리 |

#### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | Slack이 제공하는 메시지 구조를 따름. 첫 줄(상태 라벨과 장애 번호)을 제목처럼 씀 |
| Keyboard interaction | Slack이 제공. 첫 번째 버튼이 승인 |
| Label / aria-label | 상태는 글자 라벨을 항상 표시 (NFR10) |
| Contrast ratio | Slack 테마를 따름. 색에 의존하지 않음 |
| Screen reader | 상태 라벨과 장애 번호가 첫 줄이라 먼저 읽힘 |
| Focus management | Slack이 처리 |

### 조치 버튼

| Field | Value |
|---|---|
| Component | 조치 버튼 |
| Description | 승인, 거절, 자세히 보기, 실제 조치 기록 |
| Category | input |

#### States

| State | Description | Trigger |
|---|---|---|
| default | 누를 수 있음 | 상태에 맞는 버튼만 표시 |
| processing | 이미 처리 중. 두 번째 누름은 "이미 처리 중" 안내 | 같은 승인을 다시 누름 |
| hidden | 상태가 바뀌면 해당 버튼을 없앰 | 자동 회복, 실행 중 등 |

#### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| label | string | yes | — | 버튼 글자. 아이콘만 쓰지 않음 |
| action_id | string | yes | — | 누른 동작 식별자 |
| allowed_users | list | yes | 허용 목록 | Slack 사용자 ID 허용 목록 |

#### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile Slack | 세 버튼이 한 줄에 안 들어가면 Slack이 줄바꿈. 순서는 유지 |
| desktop Slack | 한 줄 |

#### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | button (Slack 제공) |
| Keyboard interaction | Slack이 제공 (Enter, Space) |
| Label / aria-label | 글자 라벨 |
| Contrast ratio | Slack 테마를 따름 |
| Screen reader | 버튼 글자가 읽힘 |
| Focus management | 모달이 열리면 첫 입력 칸 또는 제목, 닫히면 원래 메시지로 (Slack이 처리) |

### 모달 (상세 보기, 실행 확인, 실제 조치 입력)

| Field | Value |
|---|---|
| Component | 모달 |
| Description | 상세 근거 보기(M5), 실행 확인과 값 수정(M6), 실제 조치 입력(M10) |
| Category | feedback |

#### States

| State | Description | Trigger |
|---|---|---|
| default | 제목, 내용, 주요 버튼 하나 | 버튼 누름 |
| error | 입력 칸 아래 글자 오류 문구 | 허용 범위 밖 값, 빈 입력 |
| warning | 위쪽에 [낮은 신뢰도] 경고 (M6) | 신뢰도 기준값 미만 |
| blocked | 실행하지 않고 사유 안내 | 상태 변경, 권한 없음, 외부 서비스 미확인 |

#### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| title | string | yes | — | 모달 제목 |
| fields | list | no | — | 입력 칸(라벨 포함) |
| allowed_range | range | no | — | 값 수정 허용 범위(replica 1~5 등) |
| ai_value | any | no | — | AI 추천값 |
| submit_label | string | yes | — | 실행, 저장 등 |

#### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile Slack | 전체 화면에 가깝게 표시 (Slack 제공). 입력 칸은 위에서 아래로 쌓음 |
| desktop Slack | 가운데 창 |

#### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | dialog (Slack 제공) |
| Keyboard interaction | Esc는 취소, Tab으로 이동 (Slack 제공) |
| Label / aria-label | 입력 칸마다 보이는 라벨. 플레이스홀더만 쓰지 않음 |
| Contrast ratio | Slack 테마를 따름 |
| Screen reader | 오류는 글자로 입력 칸 아래에 표시 |
| Focus management | Slack이 처리 |

### 회차 보고서

| Field | Value |
|---|---|
| Component | 회차 보고서 |
| Description | 회차 결과를 담은 Markdown 파일과 그래프 이미지 [Q4] |
| Category | display |

#### States

| State | Description | Trigger |
|---|---|---|
| complete | 모든 표와 그래프 포함. 기준마다 [통과], [미달] 중 하나 | 회차 종료 |
| insufficient | 해당 시나리오에 "표본 부족" 표시, 해당 기준은 [보류(표본 부족)] | 유효 시도 5회 미만 |
| empty | "해당 회차에 장애 없음", 채널에도 한 줄 요약, 판정은 [보류(표본 부족)] | 장애 0건 |

#### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| round | number | yes | — | 회차 번호 |
| metrics | object | yes | — | 정확도, 복구 시간, 통제 지표, 비용 |
| invalid_count | number | yes | 0 | 무효 건수 |
| recovery_failed_count | number | yes | 0 | 복구 실패 건수 |

#### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile | Markdown 표와 이미지는 열람 도구가 처리. 추가 규칙 없음 |
| desktop | 같은 파일 |

#### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | 해당 없음 (Markdown 파일) |
| Keyboard interaction | 해당 없음 |
| Label / aria-label | 이미지마다 대체 글자와 같은 내용의 표 (NFR10) |
| Contrast ratio | 그래프는 색에만 의존하지 않고 범례에 글자 라벨 |
| Screen reader | 표로 읽을 수 있음 |
| Focus management | 해당 없음 |

## 입력 검증 규칙

- 값 수정은 화이트리스트 범위 안에서만 허용하고, 범위 밖 값은 입력 단계에서 막습니다. (AC4.3.2, AC5.3.2)
- 롤백의 대상 버전은 허용된 이전 버전 목록에서만 고릅니다.
- AI 추천값과 수정한 최종 값을 모두 기록합니다. (AC5.3.1)
- 실제 조치 입력이 비어 있으면 저장하지 않습니다. (AC4.4.2)

## 타이밍 규칙

| 규칙 | 값 | 시작 시점 | 근거 |
|------|----|-----------|------|
| 승인 재알림 | 15분 | 저장된 [승인 대기] 전환 시각 | AC4.1.4 |
| 무응답 만료 | 30분 | 저장된 [승인 대기] 전환 시각 | AC4.1.5 |
| 복구 확정 기한 | 10분 안에 3분 유지 확인 | 조치 실행 완료 시점 | AC6.1.1, AC6.1.3 |
| 정상 범위 유지 | 3분 (벗어나면 처음부터 다시 셈) | 지표가 정상 범위에 들어온 시점 | AC6.1.7 |

## Assumptions & Open Questions

- 지표가 정상 범위에 들어온 시점과 3분 유지 계산의 세부(예: 첫 진입 시점)는 설계 단계에서 정합니다. [assumption]
- 모달과 버튼의 키보드 이동, 초점 관리는 Slack이 제공하는 동작을 그대로 쓴다고 가정했습니다. [Q5] [assumption]
- `[직접 대응 필요]`, `[지연 복구]` 라벨은 정식으로 둘지 설계 단계에서 정합니다. [assumption]
- 평가 회차에서 무효로 닫는 건의 Slack 표시는 정하지 않았습니다. [assumption]
- 리뷰에서 나온 Minor 항목은 설계 단계에서 다룹니다. (1) `mockups.md` M10 마지막 항목과 이 문서 상태 전환 설명의 "같은 실제 조치 기록 모달이 열리는 상태" 목록에 `[직접 대응 필요]`가 빠져 있습니다. 상태 표와 AC4.4.1에는 들어 있습니다. (2) M3-b의 승인과 거절 경로, `[직접 대응 필요]`의 15분 재알림은 상태 전환 표에만 있고 사용자 흐름 표에는 없습니다. [assumption]
- M3-b의 `[직접 대응 필요]` 타이머(15분 재알림만, 30분 만료 없음)는 이 단계에서 정했고 스토리 인수 기준이 아직 없습니다. 재알림 시작 시각은 저장된 `[직접 대응 필요]` 전환 시각으로 가정합니다. [assumption]
- 낮은 신뢰도이고 1순위에 조치가 없는 경우(M3-b)는 요청에 따라 그렸지만 스토리 표의 첫 조각 범위에 없어 첫 조각 이후로 둡니다. 이 경우의 스토리 인수 기준은 아직 없습니다. [assumption]
- 거절 권한과 자세히 보기 공개 범위(허용 목록 밖은 거절 불가, 자세히 보기는 누구나)는 이 단계에서 정했고 스토리 인수 기준(AC5.4.1)에는 거절이 명시되어 있지 않습니다. [assumption]
- 버튼 이름 통일("실제 조치 기록")에 맞춰 `stories.md`의 AC4.4.3과 `requirements.md`의 FR5.4 글자도 고쳤습니다.
