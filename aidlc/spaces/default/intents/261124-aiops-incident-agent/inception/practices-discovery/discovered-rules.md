# 발견된 규칙

본인이 명시한 하드 제약만 규칙으로 올립니다. 아래 항목은 인터뷰 Q6에서 본인이 확정했습니다. 실무 방식(브랜치, 테스트 순서 등)은 여기에 넣지 않았습니다.

## Mandated

- ALWAYS 사람의 승인을 받은 뒤에만 조치를 실행합니다. (intent-statement, Q14, Q6)
- ALWAYS AI가 실행하는 조치를 롤백, 재시작, 스케일 조정의 화이트리스트로 제한합니다. (intent-statement, Q6)
- ALWAYS LLM에 데이터를 보내기 전에 민감 정보를 마스킹합니다. (scope C10, Q6)
- ALWAYS 실행 직전에 장애 상태와 승인자 권한(Slack 사용자 ID 허용 목록)을 다시 확인합니다. (Q6)
- ALWAYS 승인 시 값 수정은 화이트리스트 범위 안에서만 허용하고, AI 추천값과 수정값을 모두 기록합니다. (Q6)

## Forbidden

- NEVER 사람이 Slack에서 직접 입력한 조치를 시스템이 실행하지 않습니다. 기록만 합니다. (scope Out, Q4, Q6)
- NEVER 화이트리스트에 없는 조치를 AI가 실행하지 않습니다. (intent-statement, Q6)
