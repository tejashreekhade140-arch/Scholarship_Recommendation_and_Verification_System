# ScholarSpot — Password Reset and Authenticated Change Password API

**Documentation update: 30 December 2026.** Backend contract baseline: supplied 28 December backend snapshot, identified as `29e85aa`; the owner reports `develop` now at `b08f4d7` (database fixtures and restore documentation added). The live repository was not independently fetched. Frontend integration is still in progress. The [backend audit](../testing/BACKEND_AUDIT_2026-12-28.md) reports 225 passing automated tests, 68 isolated API checks and 8 mocked collector checks; these do not prove production readiness or browser end-to-end acceptance.

**Handoff baseline:** 26 December 2026 — `develop` commit `29e85aa` (cleanup); 225/225 local backend tests passed after cleanup. Frontend commit last inspected: `5fe88bc`; fetch current branches before integration.


**Audience:** Frontend development partner
**Backend:** Django 5.2.20 + Django REST Framework
**Local base URL:** `http://127.0.0.1:8000/api/auth/`

## 1. User flow

1. Enter the registered email on the Forgot Password screen.
2. Request an OTP. If the request is eligible, ScholarSpot sends a six-digit OTP to that email.
3. Enter the OTP on the verification screen.
4. On successful verification, keep the returned reset token in memory and open the Reset Password screen.
5. Enter and confirm the new password.
6. On successful reset, redirect to Login. The user can sign in with the new password.

All three password reset endpoints accept JSON. A login token is not required. Use `Content-Type: application/json`.

## 2. Endpoints

| Method | Path | Required request fields |
|---|---|---|
| POST | `/api/auth/forgot-password/` | `email` |
| POST | `/api/auth/verify-otp/` | `email`, `otp` |
| POST | `/api/auth/reset-password/` | `email`, `reset_token`, `new_password`, `confirm_password` |

### 2.1 Request OTP

`POST /api/auth/forgot-password/`

Request:

```json
{
  "email": "student@example.com"
}
```

Response — HTTP 200:

```json
{
  "message": "If the email is registered and eligible, an OTP will be sent."
}
```

This response is intentionally generic. It does not confirm whether the account exists or whether a new email was sent. The service may suppress delivery because of a resend cooldown or request limit. An invalid email format returns HTTP 400 with field validation errors.

Frontend behavior: display a neutral confirmation, move to the OTP screen, and start a 60-second resend countdown. Do not claim that email delivery is guaranteed.

### 2.2 Verify OTP

`POST /api/auth/verify-otp/`

Request:

```json
{
  "email": "student@example.com",
  "otp": "012345"
}
```

Keep the OTP as a string so leading zeroes are not lost.

Successful response — HTTP 200:

```json
{
  "message": "OTP verified successfully.",
  "reset_token": "<reset-token-returned-by-api>"
}
```

Invalid, expired, used or blocked OTP — HTTP 400:

```json
{
  "error": "Invalid or expired OTP."
}
```

A malformed OTP may instead receive field validation errors. A successful OTP is consumed and cannot be used again. The reset token is separate from the original OTP.

### 2.3 Reset password

`POST /api/auth/reset-password/`

Request (illustrative placeholders only):

```json
{
  "email": "student@example.com",
  "reset_token": "<reset-token-returned-by-api>",
  "new_password": "<new-password>",
  "confirm_password": "<new-password>"
}
```

Successful response — HTTP 200:

```json
{
  "message": "Password reset successfully."
}
```

Invalid, expired or already used reset token — HTTP 400:

```json
{
  "error": "Invalid or expired reset token."
}
```

Password mismatch example — HTTP 400:

```json
{
  "confirm_password": [
    "Passwords do not match."
  ]
}
```

Password validation errors may appear under `new_password`. Display these errors beside the password input. After success, clear the reset token and password fields, then redirect to Login.

## 3. Confirmed security and timing configuration

| Setting | Value |
|---|---:|
| OTP length | 6 digits |
| OTP expiry | 5 minutes |
| Reset token expiry | 10 minutes after successful verification |
| OTP resend cooldown | 60 seconds |
| Maximum OTP sends | 5 per hour |
| Maximum failed OTP attempts | 5 |
| Reuse | OTP and reset token are each single-use |

A newly issued OTP invalidates an older reset token. A successful password reset consumes the reset token and blacklists outstanding, unexpired refresh tokens. The latest backend enables `CHECK_REVOKE_TOKEN=True`, so an old access token is rejected when the current password hash changes. Users with JWTs issued before this setting may need to log in again.

The backend enforces the limits. Frontend timers are for user experience, not authorization. Email delivery may take time; check the inbox and spam folder.

## 4. Authenticated change password (Student and Admin)

`POST /api/auth/change-password/`

Headers: `Authorization: Bearer <access-token>`, `Content-Type: application/json`.

```json
{
  "current_password": "<current-password>",
  "new_password": "<new-password>",
  "confirm_password": "<new-password>"
}
```

HTTP 200:

```json
{"message":"Password changed successfully. Please log in again."}
```

HTTP 400: `current_password` for an incorrect current password, `new_password` for weak or identical password, `confirm_password` for mismatch. Validation can return arrays of messages; missing fields also return 400. Access requires an active authenticated account (401 for missing/invalid bearer). The change endpoint uses a minimum new length of eight and configured Django password validators. It verifies the current password, hashes the new password, invalidates existing OTP/reset credentials while preserving OTP rate limits, and blacklists outstanding unexpired refresh tokens. Password-based JWT revocation means old access tokens stop authenticating. The response does not return new tokens.

On success clear access/refresh tokens and password field state and redirect to `/login`. Do not attempt an authenticated logout using the now revoked access token. Require real credentials for admin; do not offer an auth bypass. Test account isolation. The 11 dedicated change-password tests passed in the reported local suite, including old/new login and old-token rejection.

## 5. Frontend integration checklist

- Validate email format and normalize email consistently.
- Accept exactly six numeric OTP characters, kept as a string.
- Disable repeat submission while an API request is in progress.
- Provide a 60-second resend countdown without bypassing backend limits.
- Display generic OTP request confirmation and actionable errors.
- Keep the reset token only in temporary memory where possible; do not place it in a URL, log it, or expose it in the interface.
- Provide new password and confirm password inputs.
- Send both password fields to the reset endpoint.
- Clear password and reset-token state on success or cancellation.
- Use HTTPS for production. Never put Gmail SMTP credentials in frontend code or source control.

## 6. Integration and test status

The backend developer confirmed the following during local testing:

- Database migrations and Django system check passed.
- Request OTP, verify OTP and reset password endpoints were exercised.
- Login with the new password succeeded.
- Real Gmail SMTP test email and password reset OTP were received.
- Hourly OTP send limit was confirmed by the database.
- Reuse of an OTP and reset token was rejected.
- Automated invalid/expired OTP tests were added; the complete reported suite now has 225 passing tests.

Frontend must use `/api/auth/verify-otp/`, not `/api/auth/verify-reset-otp/`. Frontend integration is being developed separately and has not been verified here. Use a non-delivering email backend for local synthetic demo data; a real controlled test email is required to demonstrate inbox OTP delivery. Gmail SMTP credentials are local environment settings, not part of this API contract. Production deployment and broader security testing remain outside the scope of the local tests.

**Backend result:** The normal password reset flow is working locally and is ready for frontend integration.

## 7. JWT session contract

Login and registration return `tokens.access`, `tokens.refresh`, `user` and `message`. Refresh `POST /api/auth/token/refresh/` with `{ "refresh": "<refresh-token>" }`; the configured 2-hour access/7-day refresh policy rotates refresh tokens and blacklists the previous refresh on rotation. Save the replacement together with access, avoid concurrent refresh attempts, and fail back to login if refresh fails. Login is available to Student and Admin; public registration creates Student only. `GET /api/auth/me/` returns current user directly. Logout `POST /api/auth/logout/` sends current refresh with access header and blacklists refresh; clear local session afterwards. Normal logout does not by itself revoke an already issued access token; avoid claiming otherwise. Avoid exposing secrets to logs, URLs or Git.
