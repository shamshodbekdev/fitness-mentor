# deploy/

| File | Purpose |
|---|---|
| `setup_server.sh` | One-time host preparation: `fitness` user, runtime dirs, dedicated Redis |
| `deploy.sh` | Idempotent redeploy: pull, deps, migrate, build, publish, restart our units, health checks; `--vhost` applies the proxy block with backup, graceful reload and auto-rollback |
| `backup.sh` | Nightly `pg_dump` (custom format) with 7-day retention, run by `fitness-backup.timer` |
| `systemd/` | `fitness-api`, `fitness-worker`, `fitness-redis`, `fitness-backup.service/.timer` |
| `openlitespeed/fitness-mentor.vhost.conf` | Managed vhost block (proxy contexts, cache and security headers) |
| `openlitespeed/apply-vhost.sh` | Inserts or replaces the managed block, with a timestamped backup |
| `openlitespeed/htaccess` | SPA fallback published to the document root |
| `redis/fitness-redis.conf` | Redis config (password via `/etc/fitness-mentor/redis-secret.conf`) |

See [../docs/deployment.md](../docs/deployment.md) for the full runbook.
