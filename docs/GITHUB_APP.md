# GitHub App activation status

The private App is registered and installed only on `Chava-Sai/patchpilot-sample`. Its installation token sees exactly that repository. The Vercel receiver is configured and a real GitHub issues.opened delivery received HTTP 202.

See [live deployment and operation](DEPLOYMENT.md) for the current architecture, credentials, worker, tests and recovery. The original local registration helper is `scripts/register_app.py`; it is stopped after installation and must not be exposed publicly.

Permissions are Contents write, Issues write (durable labels), Pull requests write and implicit Metadata read. No administration or merge API exists.
