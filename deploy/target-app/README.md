# 감시 대상 앱

이 폴더는 `deploy/argocd/apps/target-app.yaml` Application 이 가리키는 곳입니다. 기존 이커머스 MSA(원본 저장소)의
서비스 3개(product-api, order-api, payment-api)와 MySQL 8.0, Redis, 시험용 부하 생성기를 `target-app` 네임스페이스에 올립니다.
자세한 설명(이미지 만드는 법, 시나리오 (a), 복구 판정, 추정한 부분)은 `target-app/README.md` 를 보세요.

- 이 Application 은 자동 동기화가 꺼져 있습니다. 사람이 처음에 한 번 동기화합니다.
- 이 폴더의 모든 Pod 는 메모리 요청과 상한을 가집니다 (자원 배분 표의 1.2GB 안).
- 서비스는 ClusterIP 로만 노출합니다. 비밀 값은 넣지 않습니다 (Secret 은 `scripts/secrets-apply` 가 만듭니다).
- 원본 저장소의 접속 정보, 계정 ID, 도메인, 매니페스트는 옮기지 않았습니다.
