# Security and data handling

This repository is an educational portfolio application. Use synthetic records only until a real institutional security and privacy review is completed.

- Passwords are salted and hashed with scrypt. Sessions are signed; no secrets or default administrator password are committed.
- POST requests require CSRF tokens. Role and object-level checks restrict student access to their own records.
- Login failures are tracked using HMAC fingerprints with a 15-minute window (5 per account or 30 per IP). This is a best-effort database throttle, not an atomic distributed rate limiter. Reverse-proxy deployments must configure trusted client IP handling and independent edge rate limiting.
- Audit entries record action, actor and optional student ID, not passwords or form contents. The application exposes no audit deletion route. Database administrators can still modify events; this is not tamper-proof logging.
- Excel strings are escaped to prevent spreadsheet formula injection.
- Use HTTPS, `COOKIE_SECURE=1`, unique secrets, a private database, and `ALLOW_REGISTRATION=0` in institutional deployments. Demo accounts and the demo launcher must not be deployed publicly.
- Missing enterprise controls include identity verification, MFA, password recovery, retention policies, monitoring and external security assessment.

Report issues privately to the repository owner. Never include student records or credentials in public issues.
