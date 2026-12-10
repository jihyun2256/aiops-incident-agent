# External Dependency Map

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/delivery-planning/bolt-plan.md` (Bolt 순서). 이 파일만 열어도 읽히도록 Bolt를 아래에 풀어 적었습니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (NFR11 리전, 제약)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work.md` (Unit 정의)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/practices-discovery/team-practices.md` (팀 방식)
- `delivery-planning-questions.md` Q6 [Q6]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 용어

- **Bolt**: Construction을 한 번 통과하는 한 묶음입니다. 이 계획에서는 Unit 하나가 Bolt 하나입니다(B1=U0, B2=U1, B3=U3, B4=U2, B5=U4, B6=U5, B7=U6).
- **외부 의존**: 이 프로젝트 팀 밖에서 준비되어야 하는 서비스, 계정, 승인입니다.

## 외부 의존 목록

| 항목 | 필요한 Bolt | 준비 상태 | 준비 책임 | 늦으면 막히는 것 | 늦거나 막혔을 때 대안 |
|------|-------------|-----------|-----------|------------------|------------------------|
| GitHub 저장소와 GitHub Actions | B1(U0) | 미준비 | 사람 | U0의 CI와 `main` 감시(ArgoCD)가 시작되지 않음 | B1 시작 전에 저장소를 만들고 git init과 첫 커밋을 합니다 [Q6] |
| Amazon Bedrock us-east-1의 Claude 모델 접근 | B1(U0)에서 확인, B2(U1)부터 사용 | 미확인 | 사람 | 분석(LLM 호출)과 U1 흐름 전체가 막힘 | B1 시작 전에 확인합니다. 막히면 같은 계정에서 쓸 수 있는 다른 Claude 모델이나 다른 리전을 씁니다. **다른 리전을 쓰면 요구사항의 NFR11(리전은 us-east-1)도 함께 고쳐야 합니다.** [Q6] |
| 대상 앱(기존 이커머스 MSA 또는 Online Boutique) 구동 | B1(U0)에서 판단, B2와 B6에서 사용 | 판단 전 | 사람과 AI 개발 에이전트 | 장애 주입과 평가 대상이 없음 | B1에서 기존 MSA를 하루 안에 구동하지 못하면 Online Boutique로 전환합니다 [Q6] |
| Slack 앱(Socket Mode)과 장애 전용 채널, 승인자 사용자 ID | B2(U1) | 미준비 | 사람 | 제안, 승인, 알림 표시가 막힘 | B2 시작 전에 개인용 워크스페이스에 앱과 채널을 만들고 사용자 ID를 확인합니다 [Q6] |
| 개인 AWS 계정과 월 50달러 예산 알림 | B7(U6) | 계정은 있음, 예산 알림은 미설정 | 사람 | EKS 시연 배포가 막힘 | B7 시작 전에 예산 알림을 설정합니다 [Q6] |
| Chaos Mesh, ArgoCD 등 오픈소스 도구 설치 | B1(U0) | 미설치 | AI 개발 에이전트 | 장애 주입과 배포 반영이 막힘 | 클러스터 안에 설치하는 오픈소스라 승인 대기는 없습니다. 메모리 부족이면 B1의 실측 결과로 구성을 줄입니다 [assumption] |

## 승인과 소요 시간

- Bedrock 모델 접근 승인과 Slack 앱 생성에 걸리는 시간은 확인되지 않았습니다. 각 항목의 소요 시간은 사람이 Bolt 시작 전에 확인합니다. [assumption]
- 팀 밖 사람의 승인이나 다른 팀의 전달은 없습니다. (1인 프로젝트)

## Assumptions & Open Questions

- Bedrock 접근이 막혀 다른 리전을 쓰는 경우의 요구사항 수정(NFR11)은 그때 해당 단계로 돌아가 처리합니다. [Q6]
- 외부 서비스의 요금, 호출 한도(Slack, Bedrock)는 확인하지 않았습니다. 비용 한도는 `bolt-plan.md` B6의 평가 비용 확인에서 다룹니다. [assumption]
