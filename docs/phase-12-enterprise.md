
## Deployment checklist
- APP_ENV=org, IDLE_SHUTDOWN_MINUTES=0, AUDIT_LOG=1
- Secrets from vault only; TLS reverse proxy; SSO header X-User-Id trusted only from proxy
- Read-only DB role; approved views; statement timeout 20s; row cap 500
- Larger approved model on org server; license inventory signed
- Monitoring: API health, Ollama, DB, audit failures, latency, blocked rate
- Backups for app DB; catalog refresh nightly
- Pilot 5-10 users; feedback becomes regression cases; rerun 100-case evaluation
