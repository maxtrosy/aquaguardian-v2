# Neon PostgreSQL

Neon PostgreSQL is planned for a later phase. The current MVP backend uses in-memory demo data only.

## Current State

- Storage: in-memory
- Database enabled: no
- Demo data resets when the backend process restarts

## Future Work

The next database phase should add:

- `DATABASE_URL`
- SQLAlchemy
- Alembic
- migrations
- PostgreSQL tables for:
  - users
  - ponds
  - measurements
  - alerts
  - devices
  - settings

Example connection string without real credentials:

```text
postgresql://user:password@host.neon.tech/aquaguardian?sslmode=require
```

The real connection string must be configured as an environment variable in Render. Do not commit real database credentials.
