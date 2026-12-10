# 감시 대상 앱 자리

이 폴더는 `deploy/argocd/apps/target-app.yaml` Application 이 가리키는 곳입니다.
실제 앱 매니페스트는 대상 앱 선택 결과(기존 이커머스 MSA 또는 Online Boutique)에 따라 U0 확인 때 채웁니다.

- 이 Application 은 자동 동기화가 꺼져 있습니다. 사람이 처음에 한 번 동기화합니다.
- 이 폴더에 넣는 모든 Pod 는 메모리 요청과 상한을 가져야 합니다 (자원 배분 표의 1.2GB 안).
- 서비스는 ClusterIP 로만 노출합니다.
- 비밀 값은 넣지 않습니다 (저장소와 이미지는 공개입니다).
