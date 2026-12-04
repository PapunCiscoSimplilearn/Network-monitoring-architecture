# Hands-on 9 Security Assessment

## Baseline (Before Changes)

| Area | Classification | Evidence |
| --- | --- | --- |
| Authentication | Confirmed issue | Inventory, alert and analytics endpoints accepted anonymous requests. |
| Authorization | Confirmed issue | Device registration and status changes had no role checks. |
| Validation | Already protected; requires review | Pydantic validated device fields, IPv4, status and pagination; deployment-specific limits still need review. |
| SQL queries | Already protected | SQLAlchemy expressions bind values rather than interpolating request data into SQL. |
| XSS | Already protected; requires review | React renders values as text; keep avoiding unsafe HTML and review future dependencies. |
| Error handling | Already protected; requires review | Domain errors use controlled responses and unexpected errors return a generic message. |
| Secrets | Requires review | No login secret existed; deployment secret storage must be configured. |
| Logging | Already protected; requires review | Structured logs redact exact top-level sensitive keys and do not log request bodies. Nested fields and arbitrary messages are not automatically sanitized. |
| CORS | Requires review | No explicit cross-origin policy was configured. |

The actual baseline was 28 passing backend tests and a successful frontend build. The database held 20 devices and 8 alerts; these are learner data, not fixed lab totals. A SQLite backup was created before the users table was added.

## Current Controls

- Argon2 hashes passwords; JWT HS256 signs identity claims, not passwords. Tokens expire after 30 minutes and require `sub`, `iat` and `exp`. Active status and role are read from SQLite on every request.
- Health, login and local API documentation are public. Device, alert and analytics reads require a token. Device registration and status updates require the admin role. The simulated probe is read-only.
- Invalid credentials or tokens produce generic 401 responses with a Bearer challenge; a valid viewer receives 403 for writes. Login validation errors do not echo submitted passwords.
- Security headers set `nosniff`, frame denial and a restrictive referrer policy. CORS allows the configured local frontend origins and the required methods and headers.
- JWTs and profiles remain in React memory; logout or refresh removes the client session. A stolen token remains valid until expiry unless its user is deactivated or removed. Client-side controls do not replace backend authorization.
- `.env`, the generated local `.jwt_secret`, SQLite files and virtual environments are ignored by Git. The local signing key is generated on API startup if `JWT_SECRET_KEY` is not set; use a strong deployment-managed secret outside local development.
- Automated tests use isolated SQLite databases and cover login, token failures, roles, active/deleted users, validation, headers, CORS and seed preservation. Live checks verified both demo logins and safe profiles, anonymous inventory returning 401, and viewer writes returning 403. Admin writes were tested only against isolated data.
- The first demo-user seed run created two accounts; the second created none. The existing 20 devices and 8 alerts were preserved, and both accounts are active with their intended roles.

## Pending And Limitations

Browser checks for the admin and viewer controls, logout and refresh remain to be completed with the locally configured accounts. The application uses local HTTP and does not provide MFA, refresh tokens, token revocation, password reset or production rate limiting. Production deployment requires HTTPS, managed secrets, appropriate CORS origins, and a broader security review. Do not capture or commit passwords, hashes, tokens or local secret files.