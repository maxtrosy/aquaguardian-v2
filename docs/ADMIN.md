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
POST /auth/register
POST /auth/accept-invite
POST /auth/forgot-password
POST /auth/reset-password
POST /auth/change-password
```

Admin-created users start with `is_active=false` and `invite_status=pending_invite`.
The system sends an invitation link. It never emails plaintext passwords.
If the email cannot be sent, nothing is saved and the endpoint answers 503.

`POST /auth/register` creates an `owner` account. It is closed in production unless
`ALLOW_SELF_REGISTRATION=true`.

Changing or resetting a password, or deactivating an account, closes its open sessions at once.

## Account States

| `invite_status` | Can sign in | How it changes |
|---|---|---|
| `pending_invite` | No | The person accepts the invitation. An admin can resend it, not skip it |
| `active` | Yes | Deactivate, delete or force a password reset |
| `password_reset_required` | Yes, with the old password | The person sets a new password from the emailed link. To cut access right away, deactivate the account |
| `disabled`, `deleted` | No | Activate. An account that never accepted its invitation goes back to `pending_invite` |

`PATCH /admin/users/{user_id}` changes the name, email and role. The state only changes through its own
endpoints, and the last active admin cannot be demoted, deactivated or deleted.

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
