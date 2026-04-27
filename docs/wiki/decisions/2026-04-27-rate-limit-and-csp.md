# ADR: Rate limit and security headers shipped in iter 1

**Date:** 2026-04-27
**Status:** decided (immutable)

## Context

Before shipping, IT review requires clarity on the specific security knobs — not just "we have CSP" but the exact values.

## Decisions

### Rate limit

- **Endpoint:** `POST /api/log/home-view`
- **Limit:** 60 requests / minute per user (keyed on `session["user"]["email"]`; falls back to remote IP for unauthenticated requests).
- **Implementation:** [slowapi](https://github.com/laurentS/slowapi) `Limiter` with `key_func = _user_key` (see `api/src/abi_launchpad/limits.py`).
- **Rationale:** the endpoint commits a DB write on every call; 60/min is generous for human interaction and blocks accidental browser loops without affecting real users.

### Content-Security-Policy header

```
default-src 'self';
frame-src https://app.powerbi.com https://*.sharepoint.com;
img-src 'self' data: https:;
style-src 'self' 'unsafe-inline';
script-src 'self';
connect-src 'self';
```

- `frame-src` allows Power BI embeds and SharePoint Stream video embeds. All other frames are blocked.
- `unsafe-inline` on `style-src` is required for Tailwind CSS inline styles (e.g. the banner `style=` attribute). No `unsafe-eval`.
- `script-src 'self'` allows only scripts from the same origin (the Vite-built bundle).

### Strict-Transport-Security

```
max-age=31536000; includeSubDomains
```

One year. `includeSubDomains` is safe because the app is served from a dedicated subdomain.

### Other headers

| Header | Value | Why |
|---|---|---|
| `X-Content-Type-Options` | `nosniff` | Blocks MIME sniffing on all responses |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Limits referrer leakage to cross-origin navigations |

### Session cookie flags

Set via `starlette.middleware.sessions.SessionMiddleware`:

| Flag | Value | Why |
|---|---|---|
| `HttpOnly` | `true` (Starlette default) | JS cannot read the cookie |
| `SameSite` | `lax` | Protects against CSRF for cross-origin navigations |
| `Secure` | `false` in dev; set `true` in prod via env | Requires HTTPS in prod |
| `max_age` | 8 hours | Session expires after a workday |

## Consequences

- `frame-src` must be extended if a new embed source is added (e.g. a different video host).
- If Tailwind CSS is replaced with a different styling approach that doesn't need inline styles, remove `'unsafe-inline'` from `style-src`.
