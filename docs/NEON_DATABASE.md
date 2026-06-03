# Neon PostgreSQL

AquaGuardian v2 is prepared for PostgreSQL with Neon while keeping the in-memory MVP fallback.

## Modes

Memory mode:

```text
USE_DATABASE=false
DATABASE_URL unset
```

Database mode:

```text
USE_DATABASE=true
DATABASE_URL=postgresql://user:password@host.neon.tech/aquaguardian?sslmode=require
```

Do not commit real database credentials.

## Neon Setup

1. Create a Neon project.
2. Copy the pooled or direct PostgreSQL connection string.
3. Add `?sslmode=require` if it is not already present.
4. Configure the same string as `DATABASE_URL` in Render.

Example without real credentials:

```text
postgresql://user:password@host.neon.tech/aquaguardian?sslmode=require
```

## Migrations

From `apps/api`:

```bash
alembic upgrade head
```

The initial migration creates:

- users
- ponds
- measurements
- alerts
- recommendations
- devices
- pond_settings

## Seed

After migrations:

```bash
python scripts/seed_demo_data.py
```

Seeded users:

```text
admin@aquaguardian.com / aquaguardian123
finca@aquaguardian.com / finca12345
tecnico@aquaguardian.com / tecnico123
```

Seeded ponds:

```text
dev-admin: pond-001, pond-002, pond-003
user-finca: finca-pond-001, finca-pond-002
user-tecnico: tech-pond-001
```

Passwords use the MVP demo hash format `plain:<password>`. JWT and production password hashing are intentionally left for a later phase.
