# Feasibility & Constraints 질문

Intent Capture에서 확정한 의도(`intent-statement.md`)와 앞 단계에서 받은 요구사항 초안을 바탕으로, 실현 가능성과 제약을 판단하는 데 필요한 질문입니다. 초안에 이미 답이 있는 항목은 답을 미리 적어 두었습니다.

## Q1. [아키텍트] 연동해야 하는 시스템

요구사항 초안에 연동 대상이 이미 나와 있어 그대로 옮겼습니다. 다른 연동 대상이 있으면 알려 주세요.

- A. 초안에 적힌 대상으로 확정: Prometheus(지표), Loki(로그), OpenTelemetry(트레이스), Alertmanager(알림), ArgoCD(배포 이력과 롤백), Chaos Mesh(장애 주입), Slack(제안과 승인), Amazon Bedrock(LLM), 감시 대상 이커머스 앱
- B. A에 더해 다른 시스템도 연동함 (Other에 적음)
- C. Not yet defined (아직 정하지 않음)
- X. Other (please specify)

[Answer]: A (요구사항 초안의 FR-1~FR-6과 미정 항목에서 추출). (2026-11-25T06:40:00Z, **Mode:** chat)

## Q2. [컴플라이언스] 규제와 데이터 취급 요구

개인 포트폴리오라 업계 규제(PCI, 개인정보보호법 등)는 없을 가능성이 큽니다. 다만 감시 대상 앱의 로그가 외부 LLM(Bedrock)으로 전달되므로, 로그에 들어갈 수 있는 데이터를 어떻게 다룰지 정해야 합니다.

- A. 규제 요구 없음. 감시 대상 앱은 테스트 데이터만 쓰므로 로그를 그대로 LLM에 보내도 됨
- B. 규제 요구는 없지만, 로그를 LLM에 보내기 전에 이메일, 카드번호 같은 민감 정보 패턴을 가림
- C. 특정 규제를 따라야 함 (Other에 적음)
- D. Not yet defined (아직 정하지 않음)
- X. Other (please specify)

[Answer]: B, X. Other (please specify): 테스트 데이터만 사용하지만, Bedrock 전송 전에 이메일과 카드번호 등 민감 정보 패턴을 마스킹하는 단계를 넣음. 실무 적용을 가정한 설계로 남김. (2026-11-25T06:50:00Z, **Mode:** chat)

## Q3. [아키텍트] 본인의 기술 경험 수준

일정과 위험도를 판단하려면 주요 기술의 경험 수준이 필요합니다. 가장 가까운 것을 고르거나 Other에 기술별로 적어 주세요.

- A. 쿠버네티스, Terraform, ArgoCD, Python 모두 실무나 프로젝트 경험이 있음
- B. 쿠버네티스와 Python은 익숙하지만, ArgoCD, Chaos Mesh, Bedrock 같은 도구는 처음 써 봄
- C. 대부분 처음 다루는 기술이며 학습하면서 진행함
- D. Not yet defined (아직 정하지 않음)
- X. Other (please specify)

[Answer]: X. Other (please specify): 익숙함: 쿠버네티스(minikube, kind, EKS 배포와 트러블슈팅), Docker, ArgoCD(GitOps 파이프라인 구축), GitHub Actions, Python(FastAPI로 Slack 연동 서버 구현). 일부 경험: Terraform(ArgoCD 설치와 애플리케이션 배포 부분 작성, VPC와 EKS 코드는 팀원이 작성). 처음: Chaos Mesh, Bedrock, Prometheus, Loki, OpenTelemetry (모니터링 체계를 직접 구축한 적은 없음). (2026-11-25T06:50:00Z, **Mode:** chat)

## Q4. [딜리버리] 일정 제약

전체 기간이 정해져야 장애 시나리오 개수(5~10개)와 평가 회차를 현실적으로 잡을 수 있습니다.

- A. 4주 이내
- B. 1~2개월
- C. 3개월 이상
- D. 정해진 마감 없음 (Not yet defined)
- X. Other (please specify)

[Answer]: B, X. Other (please specify): 1~2개월. 이후 더 심화된 버전으로 이어갈 가능성도 있음. (2026-11-25T07:00:00Z, **Mode:** chat)

## Q5. [AWS] 예산 한도

EKS는 시연 기간에만 띄우기로 했지만, LLM 호출 비용은 개발 기간 내내 발생합니다. 전체 또는 월 예산 한도가 있는지 알려 주세요.

- A. 월 50달러 이하
- B. 월 50~150달러
- C. 월 150달러 이상도 가능
- D. Not yet defined (아직 정하지 않음)
- X. Other (please specify)

[Answer]: A, X. Other (please specify): 월 50달러. 개발은 kind에서 진행하고 EKS는 시연 기간에만 띄움. AWS Budgets 알림 설정도 계획에 포함함. (2026-11-25T07:00:00Z, **Mode:** chat)

## Q6. [AWS] AWS 계정과 Bedrock 사용 준비

Bedrock의 Claude 모델은 계정과 리전에 따라 사용 신청이 필요할 수 있습니다. 현재 준비 상태를 알려 주세요.

- A. 개인 AWS 계정이 있고, 사용할 리전에서 Bedrock Claude 모델 접근이 이미 허용됨
- B. 개인 AWS 계정은 있지만 Bedrock 모델 접근은 아직 신청하지 않음
- C. AWS 계정이 아직 없음
- D. Not yet defined (아직 정하지 않음)
- X. Other (please specify)

[Answer]: X. Other (please specify): 개인 AWS 계정 있음. Bedrock Claude 모델 접근은 확인해 보지 않음. 사용할 리전은 버지니아 북부(us-east-1). Kiro는 조직 계정을 쓰지만 AWS 리소스는 개인 계정에 배포함. (2026-11-25T07:00:00Z, **Mode:** chat)

## Q7. [아키텍트] 기존 이커머스 MSA 코드의 상태

대상 앱을 kind에서 하루 안에 구동할 수 있을지 판단하기 위해, 기존 프로젝트의 상태를 알려 주세요.

- A. 컨테이너 이미지와 쿠버네티스 매니페스트(또는 Helm 차트)가 이미 있음
- B. Docker Compose로는 실행되지만 쿠버네티스 매니페스트는 없음
- C. 코드만 있고 컨테이너화되어 있지 않음
- D. Not yet defined (아직 확인하지 않음)
- X. Other (please specify)

[Answer]: A, X. Other (please specify): 로컬 PC에 저장되어 있으며, 컨테이너 이미지와 쿠버네티스 매니페스트까지 있음. (2026-11-25T07:10:00Z, **Mode:** chat)

## Q8. [아키텍트] 로컬 개발 장비 사양

kind 클러스터 하나에 감시 대상 앱, 관측 도구(지표, 로그, 트레이스), 배포 도구, 장애 주입 도구, AIOps 시스템을 모두 띄우면 메모리를 많이 씁니다. 장비의 메모리 크기를 알려 주세요.

- A. 16GB 이하
- B. 32GB
- C. 64GB 이상
- D. Not yet defined (아직 확인하지 않음)
- X. Other (please specify)

[Answer]: A, X. Other (please specify): 메모리 16GB이며 사용 가능은 4.6GB로 표시됨. 디스크는 216GB 중 44.9GB 사용 가능. Windows 환경이며 kind는 Docker Desktop(WSL2) 위에서 실행함. (2026-11-25T07:20:00Z, **Mode:** chat)

## Q9. [아키텍트] 메모리 제약에 대한 대응 (후속 질문)

메모리 16GB(사용 가능 4.6GB)는 감시 대상 이커머스 앱, 관측 도구(지표, 로그, 트레이스), 배포 도구, 장애 주입 도구, AIOps 시스템을 한 kind 클러스터에 모두 올리기에 부족할 가능성이 큽니다(추정, 실제 사용량은 구성에 따라 다름). 어떻게 대응할지 정합니다. (select all that apply)

- A. 경량 구성으로 줄임: 감시 대상 앱은 장애 시나리오에 필요한 서비스만 띄우고, 관측 도구는 보존 기간과 리소스 한도를 낮춤
- B. 트레이스 수집은 첫 버전에서 빼고 지표와 로그만으로 분석함
- C. 작업할 때 다른 프로그램을 닫고 Docker Desktop(WSL2)에 할당하는 메모리 상한을 정해 둠
- D. 메모리 증설을 고려함
- E. 먼저 경량 구성으로 실제 사용량을 측정한 뒤 다음 대응을 정함
- X. Other (please specify)

[Answer]: A, B, C, E. 감시 대상 앱은 장애 시나리오에 필요한 서비스만 띄우고, 관측 도구는 보존 기간과 리소스 한도를 낮춘 경량 구성으로 함. 트레이스 수집은 첫 버전에서 제외하고 EKS 단계의 확장 항목으로 남김. 작업 시 다른 프로그램을 닫고 WSL2 메모리 상한을 8GB로 설정함. 경량 구성을 먼저 띄워 실제 사용량을 측정하고, 부족하면 메모리 증설과 작업 시에만 EC2를 사용하는 방안 중에서 비용을 비교해 결정하며, 이 판단 시점은 Construction 첫 Unit에 둠. (2026-11-25T07:30:00Z, **Mode:** chat)

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
