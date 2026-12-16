// 대상 앱 서비스(product-api, order-api, payment-api)에 Prometheus 지표를 붙이는 미들웨어입니다.
// 원본 앱 코드는 고치지 않고, 이미지를 만들 때 Dockerfile.overlay 가 app.js 에 두 줄을 넣어 이 파일을 씁니다.
// 지표 이름은 express-prom-bundle 기본값(http_request_duration_seconds)을 따릅니다.
import promBundle from 'express-prom-bundle';

// 경로 라벨은 URL 이 아니라 Express 가 맞춘 라우트 틀(예: /products/:id)을 씁니다.
// 그래서 ID 가 바뀌어도 라벨 값이 늘지 않습니다. 어떤 라우트에도 맞지 않은 요청은 'unmatched' 하나로 모읍니다.
function routeTemplate(req) {
  if (!req.route) {
    return 'unmatched';
  }
  const base = req.baseUrl || '';
  const route = req.route.path === '/' ? '' : String(req.route.path);
  return base + route || '/';
}

export const metricsMiddleware = promBundle({
  includeMethod: true,
  includePath: true,
  includeStatusCode: true,
  // 점검 요청은 요청량과 오류율 계산에서 뺍니다.
  excludeRoutes: ['/health', '/readiness', '/metrics'],
  normalizePath: routeTemplate,
  buckets: [0.05, 0.1, 0.3, 0.5, 1, 2, 5],
  promClient: { collectDefaultMetrics: {} },
});
