# 대상 앱 (U0 확인용)

기존 이커머스 MSA(Node.js, 원본 저장소)의 일부를 kind 의 `target-app` 네임스페이스에 올려, 장애 주입과 조치를 시험할
감시 대상으로 씁니다. 원본 저장소는 읽기만 하며 수정하거나 복사하지 않습니다. 원본 이커머스 MSA 저장소의 로컬 경로는
환경 변수 `BLOSSOM_SRC` 로 지정합니다.

## 범위

| 포함 | 제외 |
|------|------|
| product-api, order-api, payment-api, MySQL 8.0, Redis, 시험용 부하 생성기 | user-api, cart-api, lex-api, S3, Lex, Aurora, ALB, Karpenter |

- payment-api 의 인증(`shared/auth.js`)은 `users` 테이블의 활성 사용자 1명을 조회합니다. user-api 는 필요 없고,
  로컬 `users` 테이블에 가상 사용자 1명을 시드합니다. 앱의 인증 코드는 바꾸지 않습니다.

## 만드는 법

1. `scripts/target-secrets-init` : `~/.aiops/secrets.env` 에 로컬 전용 `TARGET_*` 값을 무작위로 추가합니다 (값은 출력하지 않음).
2. `scripts/secrets-apply` : `target-app` 네임스페이스에 Secret 4개(`target-mysql-root`, `target-db`, `target-jwt`, `target-payment-crypto`)를 만듭니다.
3. `BLOSSOM_SRC=<원본 이커머스 MSA 저장소의 로컬 경로> scripts/build-target-images` : 원본 Dockerfile 로 이미지를 만든 뒤 지표 미들웨어를 얹고(`target-app/image/`),
   `aiops-target/{product-api,order-api,payment-api}:v1` 과 `aiops-target/product-api:v2-bad` 를 kind 에 올립니다. GHCR 게시는 아직 하지 않았습니다.
4. `kubectl apply -n target-app -f deploy/target-app/` (또는 PR 병합 뒤 ArgoCD 에서 한 번 동기화).

## 지표

- `target-app/image/metrics.js` 가 `express-prom-bundle` 로 `http_request_duration_seconds` 를 내보냅니다.
  라벨은 `method`, `path`, `status_code` 입니다. `path` 는 URL 이 아니라 라우트 틀(`/products/:id`)이라 ID 가 라벨 값을 늘리지 않고,
  어떤 라우트에도 맞지 않은 요청은 `unmatched` 하나로 모읍니다. `/health`, `/readiness`, `/metrics` 요청은 지표에서 뺍니다.
- 이 미들웨어는 이미지를 만들 때 `app.js` 의 `const app = express();` 바로 뒤에 들어가므로 모든 라우트보다 먼저 등록됩니다.
- Prometheus 가 세 서비스의 `/metrics` 를 수집합니다 (`deploy/platform/prometheus/prometheus-config.yaml` 의 `target-app` 작업).

## 시나리오 (a): 잘못된 배포 후 오류율 급증

- 정상 버전 `v1`, 오류 버전 `v2-bad`. `v2-bad` 는 product-api 의 `GET /products` 쿼리만 없는 테이블을 조회해 500 을 냅니다
  (`GET /products/:id` 와 나머지 서비스는 정상).
- `scripts/inject-scenario-a inject` 가 product-api 이미지를 `v2-bad` 로 바꾸고, `restore` 가 `v1` 로 되돌립니다.
  롤백은 `kubectl rollout undo deployment/product-api` 로도 되며 이전 리비전(v1)이 남아 있어야 합니다.
- 알림 규칙(`deploy/platform/prometheus/prometheus-config.yaml`): `TargetAppHighErrorRate`(5xx 5% 초과, 0.5건/초 이상, 30초),
  `TargetAppReplicasNotReady`(Ready replica < 목표, 30초). **기준 값은 합의된 값이 없어 임시(가정)입니다.**

## 복구 판정 (`scripts/check-recovery <서비스>`)

Pod Ready 만으로 복구라고 하지 않습니다. 아래 셋을 창(기본 120초) 동안 매 측정(15초)마다 모두 만족해야 "복구"입니다.

1. Ready replica 수 = 목표 replica 수 (목표가 1 이상)
2. 요청량이 최소 기준(기본 1건/초) 이상. 요청이 없거나 지표가 없으면 복구가 아니라 "판정 불가"(종료 코드 3)
3. 5xx 비율이 기준(기본 0.01) 이하

## DB 장애 감지

DB 가 죽으면 payment-api 의 `/readiness`(원본이 `SELECT 1` 실행)가 실패해 Service 에서 빠지므로 5xx 가 사라질 수 있습니다.
그래서 5xx 와 별개로 kube-state-metrics 기반 `TargetAppReplicasNotReady` 로 감지합니다. livenessProbe 는 `/health` 만 봐서
DB 장애로 Pod 가 다시 시작되지 않습니다. 참고: 원본의 product-api, order-api `/readiness` 는 DB 를 보지 않고 항상 ready 입니다.

## 추정하거나 원본과 다르게 한 부분

- `users`, `products` 테이블은 원본에 `CREATE TABLE` 이 없어 쿼리에서 열을 추정했습니다. 추정한 열과 키는 `deploy/target-app/mysql.yaml` 에
  `[추정]` 주석으로 표시했습니다. 실제 Aurora 의 `SHOW CREATE TABLE` 로 확인하기 전까지 가정입니다. `cart` 는 쓰지 않아 만들지 않았습니다.
- MySQL 은 `mysql_native_password` 인증으로 둡니다. 원본 앱의 `mysql2` 설정은 TLS 없이 MySQL 8.0 기본 방식(`caching_sha2_password`)을
  쓸 수 없어 접속이 거부됩니다. Aurora 와 같은 방식인지는 확인하지 않았습니다.
- MySQL 데이터는 emptyDir 이라 Pod 가 다시 만들어지면 스키마와 시드가 다시 만들어집니다.
- 테스트 토큰: `scripts/target-token [사용자 ID]` (기본 1). 서명 비밀 값은 Pod 안에서만 읽습니다.
- 원본 이미지 이름(`aiops-target/...`)은 로컬 kind 용입니다. GHCR 게시와 CI 연결은 나중에 정합니다.
