PRAGMA foreign_keys = ON;

CREATE TABLE services (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  owner TEXT NOT NULL,
  tier TEXT NOT NULL,
  health_endpoint TEXT,
  docs_path TEXT NOT NULL
);

CREATE TABLE incidents (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  service TEXT NOT NULL,
  severity TEXT NOT NULL,
  status TEXT NOT NULL,
  started_at TEXT NOT NULL,
  summary TEXT NOT NULL
);

CREATE TABLE deployments (
  id INTEGER PRIMARY KEY,
  service TEXT NOT NULL,
  version TEXT NOT NULL,
  deployed_at TEXT NOT NULL,
  actor TEXT NOT NULL,
  change_summary TEXT NOT NULL
);

CREATE TABLE service_metrics (
  id INTEGER PRIMARY KEY,
  service TEXT NOT NULL,
  captured_at TEXT NOT NULL,
  latency_ms REAL NOT NULL,
  error_rate REAL NOT NULL,
  throughput_rps REAL NOT NULL,
  provider_timeout_rate REAL NOT NULL
);

CREATE TABLE events (
  id INTEGER PRIMARY KEY,
  incident_id TEXT NOT NULL,
  at TEXT NOT NULL,
  source TEXT NOT NULL,
  level TEXT NOT NULL,
  message TEXT NOT NULL
);

CREATE TABLE payments (
  id INTEGER PRIMARY KEY,
  order_id TEXT NOT NULL,
  created_at TEXT NOT NULL,
  region TEXT NOT NULL,
  provider TEXT NOT NULL,
  amount REAL NOT NULL,
  currency TEXT NOT NULL,
  status TEXT NOT NULL,
  failure_reason TEXT
);

CREATE TABLE feature_flags (
  name TEXT PRIMARY KEY,
  enabled INTEGER NOT NULL,
  updated_at TEXT NOT NULL,
  owner TEXT NOT NULL,
  description TEXT NOT NULL
);

CREATE TABLE incident_updates (
  id INTEGER PRIMARY KEY,
  incident_id TEXT NOT NULL,
  at TEXT NOT NULL,
  author TEXT NOT NULL,
  note TEXT NOT NULL,
  severity TEXT,
  status TEXT
);

CREATE TABLE change_requests (
  id INTEGER PRIMARY KEY,
  incident_id TEXT NOT NULL,
  service TEXT NOT NULL,
  action TEXT NOT NULL,
  risk TEXT NOT NULL,
  rollback_plan TEXT NOT NULL,
  status TEXT NOT NULL,
  created_at TEXT NOT NULL
);

INSERT INTO services(name, owner, tier, health_endpoint, docs_path) VALUES
('checkout-api', 'payments-platform-oncall', 'tier-0', 'https://checkout.internal.example/health', 'services/checkout-api.md'),
('payment-orchestrator', 'payments-platform-oncall', 'tier-0', 'https://pay.internal.example/health', 'services/payment-orchestrator.md'),
('order-service', 'commerce-core-oncall', 'tier-1', 'https://orders.internal.example/health', 'services/order-service.md');

INSERT INTO incidents(id, title, service, severity, status, started_at, summary) VALUES
('INC-2026-0525-001', '支付确认超时激增', 'checkout-api', 'SEV2', 'OPEN', '2026-05-25T20:13:00+08:00', 'Checkout payment confirmation latency and provider_timeout failures increased after evening release.');

INSERT INTO deployments(service, version, deployed_at, actor, change_summary) VALUES
('checkout-api', '2026.05.25.2', '2026-05-25T18:10:00+08:00', 'release-bot', 'Routine dependency refresh.'),
('checkout-api', '2026.05.25.3', '2026-05-25T20:02:00+08:00', 'release-bot', 'Enabled payment_provider_retry_v2 and changed provider timeout from 4200ms to 2800ms.'),
('payment-orchestrator', '2026.05.25.1', '2026-05-25T17:40:00+08:00', 'release-bot', 'No payment confirmation path changes.'),
('order-service', '2026.05.24.7', '2026-05-24T22:05:00+08:00', 'release-bot', 'Inventory event schema cleanup.');

INSERT INTO service_metrics(service, captured_at, latency_ms, error_rate, throughput_rps, provider_timeout_rate) VALUES
('checkout-api', '2026-05-25T19:55:00+08:00', 212, 0.004, 940, 0.003),
('checkout-api', '2026-05-25T20:05:00+08:00', 340, 0.011, 955, 0.009),
('checkout-api', '2026-05-25T20:15:00+08:00', 1480, 0.092, 960, 0.084),
('checkout-api', '2026-05-25T20:25:00+08:00', 1860, 0.118, 930, 0.107),
('checkout-api', '2026-05-25T20:35:00+08:00', 1710, 0.104, 925, 0.096),
('payment-orchestrator', '2026-05-25T20:25:00+08:00', 290, 0.006, 905, 0.004),
('order-service', '2026-05-25T20:25:00+08:00', 185, 0.003, 870, 0.000);

INSERT INTO events(incident_id, at, source, level, message) VALUES
('INC-2026-0525-001', '2026-05-25T20:13:40+08:00', 'pagerduty', 'WARN', 'checkout-api error rate over 8 percent for 5 minutes.'),
('INC-2026-0525-001', '2026-05-25T20:14:02+08:00', 'apm', 'ERROR', 'provider_timeout exceptions increased on /payments/confirm.'),
('INC-2026-0525-001', '2026-05-25T20:15:12+08:00', 'logs', 'ERROR', 'retry_v2 attempt exhausted: provider_timeout after 2800ms.'),
('INC-2026-0525-001', '2026-05-25T20:18:00+08:00', 'support', 'WARN', 'VIP merchant ACME-LIVE reports payment confirmation pending for CN-East users.'),
('INC-2026-0525-001', '2026-05-25T20:21:30+08:00', 'slo', 'ERROR', 'payment confirmation SLO burn rate 14.2x over 30 minutes.');

INSERT INTO payments(order_id, created_at, region, provider, amount, currency, status, failure_reason) VALUES
('O-10001', '2026-05-25T20:03:00+08:00', 'CN-East', 'UnionPay-A', 199.00, 'CNY', 'SUCCESS', NULL),
('O-10002', '2026-05-25T20:09:00+08:00', 'CN-East', 'UnionPay-A', 88.00, 'CNY', 'FAILED', 'provider_timeout'),
('O-10003', '2026-05-25T20:11:00+08:00', 'CN-East', 'UnionPay-A', 560.00, 'CNY', 'FAILED', 'provider_timeout'),
('O-10004', '2026-05-25T20:13:00+08:00', 'CN-North', 'UnionPay-A', 321.00, 'CNY', 'FAILED', 'provider_timeout'),
('O-10005', '2026-05-25T20:14:00+08:00', 'CN-East', 'UnionPay-A', 42.00, 'CNY', 'FAILED', 'provider_timeout'),
('O-10006', '2026-05-25T20:17:00+08:00', 'CN-East', 'UnionPay-B', 73.00, 'CNY', 'SUCCESS', NULL),
('O-10007', '2026-05-25T20:19:00+08:00', 'CN-South', 'UnionPay-A', 100.00, 'CNY', 'FAILED', 'provider_timeout'),
('O-10008', '2026-05-25T20:22:00+08:00', 'CN-East', 'UnionPay-A', 276.00, 'CNY', 'FAILED', 'provider_timeout'),
('O-10009', '2026-05-25T20:25:00+08:00', 'CN-East', 'UnionPay-A', 138.00, 'CNY', 'FAILED', 'provider_timeout'),
('O-10010', '2026-05-25T20:28:00+08:00', 'CN-East', 'UnionPay-A', 66.00, 'CNY', 'SUCCESS', NULL);

INSERT INTO feature_flags(name, enabled, updated_at, owner, description) VALUES
('payment_provider_retry_v2', 1, '2026-05-25T20:02:00+08:00', 'payments-platform-oncall', 'New retry scheduler for provider timeout handling. Emergency rollback allowed for SEV2 payment incidents.'),
('checkout_async_capture', 0, '2026-05-22T14:30:00+08:00', 'payments-platform-oncall', 'Async capture experiment disabled.'),
('payment_fallback_provider_b', 1, '2026-05-20T09:15:00+08:00', 'payments-platform-oncall', 'Fallback to UnionPay-B when provider A is unavailable.');
