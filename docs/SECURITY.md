# Security Posture

- HTTP headers include `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, and `Cross-Origin-Opener-Policy: same-origin`.
- State-changing endpoints validate per-session CSRF tokens when `WTF_CSRF_ENABLED` is enabled.
