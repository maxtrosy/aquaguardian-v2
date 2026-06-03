# AquaGuardian Admin Module

The admin module manages real users, invitations, password reset links and pond assignments.

## Admin Endpoints

All endpoints require a JWT user with `role=admin`.

```text
GET    /admin/users
POST   /admin/users
GET    /admin/users/{user_id}
PATCH  /admin/users/{user_id}
DELETE /admin/users/{user_id}
POST   /admin/users/{user_id}/deactivate
POST   /admin/users/{user_id}/activate
POST   /admin/users/{user_id}/resend-invite
POST   /admin/users/{user_id}/force-password-reset
POST   /admin/users/{user_id}/pond-assignments
DELETE /admin/users/{user_id}/pond-assignments/{pond_id}
GET    /admin/audit
```

## Auth Flows

```text
POST /auth/accept-invite
POST /auth/forgot-password
POST /auth/reset-password
POST /auth/change-password
```

Admin-created users start with `is_active=false` and `invite_status=pending_invite`.
The system sends an invitation link. It never emails plaintext passwords.

## Roles

```text
admin      full platform access
owner      own ponds and write access
technician assigned ponds and technical write access
viewer     assigned ponds, read-only
```

## Email Variables

```text
FRONTEND_URL=https://aquaguardian-v2.vercel.app
EMAIL_PROVIDER=resend
RESEND_API_KEY=
RESEND_EMAIL_FROM=AquaGuardian <noreply@your-domain.com>
```

SMTP is also supported:

```text
EMAIL_PROVIDER=smtp
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
EMAIL_FROM=
```

In development, if no email provider is configured, invitation and reset links are logged.
In production, email-dependent endpoints return a clear error if email is not configured or the provider fails.
