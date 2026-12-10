# Project-Level Rules

> Project-specific specialisation and corrections. Loaded after `org.md` and
> `team.md` as strict-additive guidance.
> Populated by practices-discovery and the self-learning loop.
>
> Use sparingly: most teams don't need a project layer. Reach for it
> only when this specific project needs stable, durable guidance beyond the
> team practice (for example, package-specific release checks or an additional
> regression suite for a legacy component).

## Way of Working

<!-- Project-specific specialisation. Example: -->
<!-- This monorepo requires package-scoped branch names and a package owner -->
<!-- review in addition to the team's normal merge policy. -->
<!-- A project that merges into another branch than team.md names says so on its own line, read before team.md's: -->
<!-- - **Integration branch**: develop -->

## Walking Skeleton

<!-- Project-specific specialisation. Example: -->
<!-- The walking skeleton must exercise the legacy service adapter as well -->
<!-- as the new service boundary. -->

## Testing Posture

<!-- Project-specific specialisation. -->

## Guard Policy

<!-- Project-specific. Mode: strict, relaxed, or off. Strict here holds for every intent, whatever one person asks in chat; relaxed or off here applies to every intent whose policy came from its scope, unless the person sets another; changing this line changes it. A section under the retired Change Control heading, written by an earlier release, is still read. -->

## Deployment

<!-- Project-specific specialisation. -->

## Code Style

<!-- Project-specific specialisation. -->

## Tech Stack

<!-- Technology choices locked for this project. -->

## Decided

<!-- Decisions made in earlier stages that should not be re-asked. -->
<!-- Format: DECIDED: [decision] (Stage [slug], [date]) -->

## Scope Overrides

<!-- Custom scope rules for this project. -->

## Forbidden

<!-- Populated by practices-discovery affirmation gate. -->
<!-- Format: - NEVER [behavior] (affirmed [date]) -->
<!-- Example: - NEVER throw exceptions across service layer boundaries (affirmed 2026-05-17) -->

- NEVER 사람이 Slack에서 직접 입력한 조치를 시스템이 실행하지 않습니다. 기록만 합니다. (scope Out, Q4, Q6) (affirmed 2026-11-26)

- NEVER 화이트리스트에 없는 조치를 AI가 실행하지 않습니다. (intent-statement, Q6) (affirmed 2026-11-26)

## Mandated

<!-- Populated by practices-discovery affirmation gate. -->
<!-- Format: - ALWAYS [behavior] (affirmed [date]) -->
<!-- Example: - ALWAYS use Result<T,E> for fallible operations in service layer (affirmed 2026-05-17) -->

- ALWAYS 사람의 승인을 받은 뒤에만 조치를 실행합니다. (intent-statement, Q14, Q6) (affirmed 2026-11-26)

- ALWAYS AI가 실행하는 조치를 롤백, 재시작, 스케일 조정의 화이트리스트로 제한합니다. (intent-statement, Q6) (affirmed 2026-11-26)

- ALWAYS LLM에 데이터를 보내기 전에 민감 정보를 마스킹합니다. (scope C10, Q6) (affirmed 2026-11-26)

- ALWAYS 실행 직전에 장애 상태와 승인자 권한(Slack 사용자 ID 허용 목록)을 다시 확인합니다. (Q6) (affirmed 2026-11-26)

- ALWAYS 승인 시 값 수정은 화이트리스트 범위 안에서만 허용하고, AI 추천값과 수정값을 모두 기록합니다. (Q6) (affirmed 2026-11-26)

## Corrections

<!-- Project-specific corrections from human feedback. -->
<!-- Format: NEVER/ALWAYS [behavior] (learned [date]) -->
