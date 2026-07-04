# 24_SECURITY_GUIDELINES.md

## Security Goals

-   HTTPS everywhere
-   Secret management
-   Input validation
-   Rate limiting
-   SQL injection protection
-   XSS protection
-   CSRF protection
-   Dependency scanning

## Secrets

Never commit API keys. Use environment variables only.

## Authentication

Least privilege. Audit admin actions.
