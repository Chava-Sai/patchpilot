# Live deployment and operation

Public evidence site: https://patchpilot-chava-sai.vercel.app/

GitHub App: https://github.com/apps/patchpilot-chava-sai

The App is private and installed only on `Chava-Sai/patchpilot-sample`. Registration and installation were completed in Safari. Installation-token authentication was verified independently of the local GitHub CLI account.

## Hosting split

Vercel Hobby hosts curated recorded evidence and `/api/webhook`. It does not host Ollama or Kubernetes. The receiver verifies raw-body HMAC, body limits, installation ID, repository, event type, issue author and current issue eligibility. Only issues opened by `Chava-Sai` in the controlled repository can request compute. It adds `patchpilot:queued` to the issue; it never accepts source, commands, review decisions or merge requests from public visitors.

The Mac worker makes outbound requests to GitHub, claims queued issues, reads the pinned module, verifies the original and candidate, and optionally creates a **draft** PR. It exposes no inbound network port. Queue labels survive worker downtime. Local semantic keys prevent replayed execution; incomplete claims require explicit operator recovery. The queue is designed for one worker, enforced by a local file lock; it is not a distributed multi-worker queue.

The public interface is a read-only evidence preview. It has no local session token, credentials, mutable review API, live private database, or arbitrary repair endpoint. Public visitors may inspect 12 graded repository proposals and three practice repairs, share a link to a selected revision and download its evidence. The owner uses http://127.0.0.1:8765/ for live records and review.

## Restart the local worker

Start Colima and Ollama as documented in SETUP.md, then from the project root:

```sh
python3 scripts/controller_identity.py
python3 scripts/app_worker.py --publish-drafts
```

The controller credential lasts up to 24 hours. Renew it by rerunning the first command, then restart the worker. It can create/delete Jobs and ConfigMaps and read pod logs only in the `patchpilot` namespace; it cannot read Secrets or administer the cluster. The owner runs the identity-creation script with the local cluster-admin context; the repair worker uses only the restricted credential.

In another terminal, start the owner dashboard with App credentials:

```sh
python3 -c 'from patchpilot.app_config import load_app_config; from patchpilot.server import serve; load_app_config(); serve()'
```

Stop processes with Ctrl-C. Stopping the Mac worker leaves new eligible issues queued. The Vercel website and webhook receiver remain hosted, within Hobby quotas. A sleeping or disconnected Mac does not process repairs. No paid compute, domain purchase or subscription was provisioned. Local hardware and electricity still have costs.

## Queue state and recovery

`patchpilot:queued` → `patchpilot:running` → `patchpilot:done` or `patchpilot:failed`. A done result still needs human review. No accepted review merges code.

A crash after claiming work leaves a visible running label. Do not clear labels blindly: inspect `.patchpilot/runs.sqlite3` and the issue semantic key, then explicitly create a new attempt in the dashboard. Failed work is not silently retried. This avoids duplicate model spending and PR creation, but requires operator recovery.

## Secrets and redeployment

The App key and configuration are stored in ignored `.patchpilot/github-app.pem` and `.patchpilot/github-app.json`, mode 0600. The controller kubeconfig is also ignored and mode 0600. Production Vercel variables are stored as Secrets and uploaded through stdin by `scripts/configure_vercel.py`; their values are not placed in command arguments or logs. The deployment directory contains only public assets, receiver code and tests.

Build and package the React interface from the project root first:

```sh
npm ci
npm run build
python3 scripts/prepare_public.py
```

The packaging script copies only compiled assets and curated educational evidence, rejecting session tokens and repository-backed private records. The build validates hashed asset references and excludes the development-only Figma capture helper.

Then run the following from `deploy/vercel` using the installed CLI path:

```sh
../../.patchpilot/tools/node_modules/.bin/vercel deploy --prod --yes --scope httpschava-saigithubioportfolio
```

Builds run the receiver security tests. The branded domain belongs to the same project and follows production deployments. Keep deployment previews protected. The production webhook must stay reachable by GitHub; signature checks and the fixed owner/repository installation boundary protect its action.

Revoke an installation in GitHub to stop repository access. Rotate the App key and webhook secret after suspected compromise, update local files and Vercel Secrets, and redeploy. This project does not print keys in the UI or expose setup callbacks after installation.

## Verified activation

The real issue [#3](https://github.com/Chava-Sai/patchpilot-sample/issues/3) reached Vercel with HTTP 202. The local worker completed four Kubernetes checks in 15.157 seconds and `patchpilot-chava-sai[bot]` created [draft PR #4](https://github.com/Chava-Sai/patchpilot-sample/pull/4). It is unmerged, with review pending. Replaying that delivery returned 202 and left one semantic job record.

The initial deployment passed 27 Python tests, 10 receiver security tests, twelve local browser tests and public desktop/phone accessibility and exposure checks. The [workbench release](../reports/WORKBENCH_RELEASE.md) covers the latest checks. Raw evidence is under reports/app-activation.json, reports/network-policy.json and reports/public-verification.json. These deployment checks are not a held-out research result.

## Remaining boundaries

The executable language is a deliberately limited subset supporting three educational contracts. Unsupported Python is rejected. This is not a hardened runtime for arbitrary hostile repositories. Container resource limits, VM separation, source restrictions and network policy reduce the supported sample's risk; a general repository agent still requires a stronger execution design and adversarial evaluation. No SWE-bench or maintainer-acceptance claim follows from deployment.

## Operational completion additions — 11 December 2026

The worker now has durable cooperative cancellation, heartbeat leases, explicit audited recovery, no repeat of verified/published work, end-to-end issue-creation-to-terminal timing and optional exact-source GitHub Checks publication. See ONBOARDING.md for commands. Terminal records export credential-free OTLP JSON; a local Jaeger collector received a root span and four verification spans in the integration check.

The macOS login service can supervise local dependencies and the worker and renew the namespace-only credential. This improves restart behavior; it does not make a sleeping/disconnected Mac an always-on host. General hostile repositories remain outside the controlled App boundary.
