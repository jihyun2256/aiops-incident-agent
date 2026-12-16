<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations

- 2026-12-16: 리뷰(2026-12-10) 뒤에 infrastructure-specification.md의 자원 배분 표가 바뀌었습니다(2026-12-11 커밋 4c4b346). ArgoCD 컨트롤러가 192Mi 상한에서 OOMKilled가 반복되어 512Mi로 올린 것에 맞춘 변경입니다(ArgoCD 0.4GB를 0.7GB로, 합계 약 4.55GB를 약 4.85GB로).
- 2026-11-26: 기존 .gitignore 에 secrets.env 와 *.env 규칙이 이미 있어 Step 2 에서 .gitignore 를 고치지 않았습니다. *.env 는 secrets.env.example 에 걸리지 않아 부정 규칙도 필요 없습니다.
- 2026-11-26: pip 설치 명령을 사람이 거절했고 python 별칭은 Windows Store 스텁이라 pytest 와 ruff 를 실행하지 못했습니다.
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
- 2026-11-26: ArgoCD 는 core-install 로 설치하고 메모리 상한은 scripts/up 이 kubectl set resources 로 설정합니다. 대시보드, dex, 알림을 빼서 0.4GB 예산을 맞추기 위함입니다.
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions

- 2026-12-16: 열린 질문(U1 설계에서 확정). 대상 앱의 알림 기준과 복구 기준은 합의된 값이 없어 임시 값(가정)으로 시험했습니다. 알림 기준(`TargetAppHighErrorRate`): 5xx 비율 5% 초과, 요청량 0.5건/초 이상, 30초 지속. 복구 기준(`scripts/check-recovery`): 요청량 1건/초 이상, 5xx 비율 0.01 이하, Ready replica = 목표 수, 기본 120초 유지. 위치: `deploy/platform/prometheus/prometheus-config.yaml`의 `target-app-rules.yml`, `scripts/check-recovery`의 기본값.
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
