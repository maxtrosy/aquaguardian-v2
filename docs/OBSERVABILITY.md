# AquaGuardian v2 — Observability

## Endpoints

| Endpoint | Auth | Purpose |
|---|---|---|
| `GET /health` | No | Liveness — used by Render health check |
| `GET /ready` | No | Readiness — checks DB, ML engine, JWT config |
| `GET /version` | No | Build metadata, never exposes secrets |
| `GET /metrics/simple` | No | In-memory request counters |

### GET /health

Lightweight. Always returns 200 if the process is alive. Does NOT probe the database.
Use this as Render's health check path.

```json
{
  "status": "ok",
  "service": "aquaguardian-api",
  "version": "2.0.0",
  "environment": "production",
  "storage": "database",
  "database_enabled": true,
  "timestamp": "2026-06-03T10:00:00Z",
  "request_id": "abc-123"
}
```

### GET /ready

Probes dependencies. Returns 200 if ready, 503 if a critical check fails.

```json
{
  "status": "ready",
  "checks": {
    "database": { "status": "ok", "message": "Connected" },
    "ml":       { "status": "fallback", "engine": "rules-fallback", "message": "..." },
    "auth":     { "status": "ok", "message": "JWT secret configured" }
  },
  "timestamp": "...",
  "request_id": "..."
}
```

**Do NOT use `/ready` as Render's health check** — it may return 503 temporarily during DB cold start and kill the instance.

### GET /version

```json
{
  "name": "AquaGuardian API",
  "version": "2.0.0",
  "git_sha": "abc1234",
  "build_time": "2026-06-03T10:00:00",
  "python_version": "3.11.x",
  "auth_mode": "jwt",
  "ml_engine": "rules-fallback",
  "legacy_demo_login_enabled": false
}
```

### GET /metrics/simple

In-memory counters. Resets on every restart.

```json
{
  "uptime_seconds": 3600,
  "requests_total": 1250,
  "requests_by_status": { "2xx": 1200, "4xx": 45, "5xx": 5 },
  "last_request_at": "...",
  "started_at": "..."
}
```

---

## X-Request-ID

Every request gets a unique ID:
- If the client sends `X-Request-ID: my-id`, the same ID is echoed back. Up to 64 letters, numbers, dots, colons, dashes or underscores; anything else is replaced.
- Otherwise, a UUID4 is generated.
- The ID appears in: response headers, `/health` body, `/ready` body, `/version` body, `/metrics/simple` body, and error responses.
- Use it to correlate logs in Render's log viewer.

Example:
```powershell
Invoke-WebRequest -Uri "https://aquaguardian-api-cz91.onrender.com/health" `
  -Headers @{ "X-Request-ID" = "my-debug-session-1" }
```

---

## Logging

Format: `TIMESTAMP LEVEL [logger] message`

Example:
```
2026-06-03T10:00:00 INFO [app.request] request_completed method=GET path=/ponds status=200 duration_ms=12.4 request_id=abc-123
2026-06-03T10:00:01 ERROR [app.request] request_completed method=POST path=/measurements status=500 duration_ms=5.1 request_id=def-456
```

### What is NOT logged (security)

- Authorization header value
- Request/response bodies
- DATABASE_URL (only masked `host/dbname`)
- JWT_SECRET_KEY
- Passwords
- Full tokens

### Variables

| Variable | Default | Description |
|---|---|---|
| `LOG_LEVEL` | `INFO` | Python log level: DEBUG, INFO, WARNING, ERROR |
| `REQUEST_LOGGING` | `true` | Enable/disable per-request logs |
| `APP_VERSION` | `2.0.0` | Shown in `/version` and `/health` |
| `GIT_SHA` | `RENDER_GIT_COMMIT`, or `local` | Git commit SHA. Render provides it |
| `BUILD_TIME` | `local` | Deploy timestamp |

---

## Security Headers

Every response, errors included, carries `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
`Referrer-Policy: no-referrer` and `Cache-Control: no-store`. In production it also carries `Strict-Transport-Security`.

---

## Smoke Test

```powershell
# Test production
cd apps/api
.\scripts\smoke_api.ps1

# Test local
$env:API_BASE_URL = "http://localhost:8000"
.\scripts\smoke_api.ps1
```

---

## Reviewing logs in Render

1. Go to your Render dashboard → Service → Logs
2. Filter by `request_id` to trace a specific request
3. Filter by `ERROR` to find 5xx issues
4. Look for `[migrations]` prefix for migration logs on deploy

---

## Limitations (MVP)

- Metrics are in-memory and reset on every restart
- No Prometheus/Grafana integration yet
- No distributed tracing (OpenTelemetry)
- No Sentry error tracking yet
- `/metrics/simple` is public — protect in a future phase

## Future (see ROADMAP.md)

- Prometheus metrics endpoint (`/metrics`)
- OpenTelemetry tracing
- Sentry error tracking
- Structured JSON logging
- Alerting on 5xx rate
