# Run your own controlled PatchPilot App

This project supports one selected Python sample repository per installation. It is not a public service for arbitrary repositories. No paid model API is required. The browser preview is independent of the local execution worker.

1. Clone the full source; run `npm ci`, `npm run build` and the Python tests. Python 3.11+ and Node 22 are required. See SETUP.md for Colima, Docker, kind, kube-router and the local Ollama model.
2. Copy `examples/sample_repo` into a repository you own named `patchpilot-sample`. Keep its calculator module and tests. The supported issue contract is empty-input validation for `mean(values)`.
3. Register a separate private GitHub App with the owner-reviewed manifest:
   `python3 scripts/register_app.py https://YOUR-PROJECT.vercel.app --owner YOUR-LOGIN --name "PatchPilot YOUR-LOGIN"`.
   Open its loopback setup page on the same computer. Review the requested Contents, Issues, Pull requests and Checks write permissions. Install on ONLY the sample repository. Credentials remain in ignored owner-readable `.patchpilot` files.
4. The loader defaults the controlled repository to the registered App owner's `patchpilot-sample`. To use a different sample name, add `repository` and optionally `issue_author` to the local config. The worker supports one repository; it refuses a comma-separated list. It still uses the fixed calculator contract, never arbitrary shell commands.
5. Link your own Vercel Hobby project and install its CLI in the ignored tools directory or use an existing official CLI. Run `python3 scripts/configure_vercel.py --scope YOUR-VERCEL-SCOPE` to upload production-only secrets over stdin. Build, package with `python3 scripts/prepare_public.py`, and deploy `deploy/vercel`. Never deploy the repository root or `.patchpilot`.
6. Run `python3 scripts/controller_identity.py`, then `python3 scripts/app_worker.py --publish-drafts --publish-checks`. For a login service on macOS, use `python3 scripts/local_service.py install`. It works only while your Mac is awake and connected. `status` shows its heartbeat; `uninstall` disables it without deleting evidence.
7. Open a supported issue using the configured owner's account. Inspect queued/running/done/failed labels, local evidence and the resulting draft PR. Passing verification creates an exact-source check summary when Checks permission is approved. A draft remains unmerged until a person decides.

## Maintenance and recovery

- Status: `python3 scripts/app_worker.py --status`.
- Cooperative cancel: `python3 scripts/app_worker.py --cancel RUN_ID`. The current bounded operation finishes before cancellation takes effect. Model requests can take up to 180 seconds; tests have container deadlines.
- Recovery: stop the worker first, inspect the failed/stale run, then `python3 scripts/app_worker.py --recover ISSUE_NUMBER --reason "explanation of infrastructure recovery"`. A running claim needs an expired 120 second heartbeat. A verified or published proposal cannot be retried this way. The previous run and reason remain in the recovery audit.
- Successful work is never automatically retried. Queue polling can recover from network outages without repeating model execution. A failed PR publication is an integration failure, not a successful repair delivery.
- Traces: each terminal run has a credential-free OTLP JSON file under `.patchpilot/traces`. Set `PATCHPILOT_OTLP_ENDPOINT=http://127.0.0.1:4318/v1/traces` for a local collector. Collector failure preserves file evidence and does not change test outcomes. Jaeger may be run locally; its UI binds only to loopback.
- Keep keys, controller credentials and SQLite private. Revoke the App installation to stop access. This setup deliberately avoids public multi-tenant compute and automatic merging.
