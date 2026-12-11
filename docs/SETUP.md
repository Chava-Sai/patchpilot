# Local setup and restart

Verified on Apple Silicon macOS with 24 GiB RAM. Linux can use native Docker instead of Colima. This setup creates no cloud infrastructure.

## Installed tools

Colima 0.10.3, Docker CLI 29.10.1, Ollama 0.40.21, kubectl 1.37.4, kind 0.33.0. Browser dependency versions are pinned by package-lock.json. Python 3.11+ is supported; checks here ran with Python 3.15.3.

```sh
brew install colima docker ollama kubectl kind
colima start --profile patchpilot --cpu 4 --memory 6 --disk 30 --vm-type vz
```

The app explicitly uses Docker context `colima-patchpilot` and Kubernetes context `kind-patchpilot`. Set their environment variables when using different runtimes.

## Start inference

Keep this process running in a terminal:

```sh
OLLAMA_NO_CLOUD=1 OLLAMA_HOST=127.0.0.1:11434 ollama serve
```

In another terminal:

```sh
ollama pull qwen2.5-coder:3b
```

The download is about 1.9 GB. Verified digest: `f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225`. Tags can change; every AI attempt records the installed digest. Remote/cloud model entries are rejected.

## Prepare verification

From the project root:

```sh
docker --context colima-patchpilot build -f deploy/Dockerfile.runner -t patchpilot-runner:local .
DOCKER_CONTEXT=colima-patchpilot kind create cluster --name patchpilot --wait 60s
DOCKER_CONTEXT=colima-patchpilot kind load docker-image patchpilot-runner:local --name patchpilot
kubectl --context kind-patchpilot apply -f deploy/kubernetes.yaml
```

Create the cluster only once. Later starts use `colima start --profile patchpilot`; check `kubectl --context kind-patchpilot get nodes`. Reload the runner image after rebuilding. The pilot manifest records the actual image ID. The Dockerfile base tag is not an immutable experiment pin; use the recorded digest for reproduction.

The deployed cluster now uses kube-router alongside kindnet to enforce policy. Apply deploy/kube-router-policy.yaml after creating a new cluster, and run python3 scripts/check_network.py to verify enforcement. Use this cluster only for controlled samples. Docker's `--network none` path disables container networking. Neither runner receives GitHub credentials or service-account tokens.

## Start the workbench

Fixtures only:

```sh
python3 -m patchpilot serve
```

For the authorized private sample:

```sh
PATCHPILOT_GITHUB_AUTH=gh PATCHPILOT_REPOSITORIES=Chava-Sai/patchpilot-sample python3 -m patchpilot serve
```

Open http://127.0.0.1:8765/. The CLI must already be signed into the intended GitHub account. The app does not switch accounts. Local `gh` is a development fallback, not App installation.

A terminal-driven sample repair:

```sh
PATCHPILOT_GITHUB_AUTH=gh PATCHPILOT_REPOSITORIES=Chava-Sai/patchpilot-sample python3 -m patchpilot issue Chava-Sai/patchpilot-sample 1 --backend kubernetes
```

Inspect the resulting attempt in the UI, then explicitly create its draft PR. Accepting a patch records only a local review; it never merges or automatically publishes.

## Restart and storage

Stop the workbench and Ollama with Ctrl-C in their terminals. Stop project compute with `colima stop --profile patchpilot`. Restart Colima, Ollama, then the workbench. No login service was installed.

Records: `.patchpilot/runs.sqlite3`. Models: `~/.ollama`. Disposable inputs: `~/.patchpilot/scratch` (removed after each attempt). VM storage: the Colima profile. Reports under `reports/` are retained. Restarted unfinished attempts become interrupted; retries are explicit. Webhook semantic keys persist and never automatically retry failed attempts.

Environment settings are listed in `.env.example`. It is a reference file, **not automatically loaded**. Export settings in the launching shell; keep private keys outside the repository. Use `--port` to change the workbench port.

Browser checks use port 8766 and `.patchpilot/browser-tests.sqlite3`: `npm ci`, `npx playwright install chromium`, `npm run test:browser`. Scripted browser scenarios need no model or container installation.

For the installed App, production worker and restricted controller credentials, follow [DEPLOYMENT.md](DEPLOYMENT.md).

## Frontend development

The redesigned UI uses React, TypeScript, Vite, Motion and Radix Dialog. From the project root:

```sh
npm ci
npm run build
python3 -m patchpilot serve
```

Open http://127.0.0.1:8765/ for private owner controls. For live editing, run `npm run dev` in another terminal and open http://127.0.0.1:5173/; its API proxy targets the local server. Add `/?preview` to inspect the read-only recorded experience. The compiled UI lives under `web/dist`; without it the server retains its legacy static fallback.

`npm run test:browser` builds on the compiled assets, so rebuild after frontend changes. It uses an isolated database on port 8766 and scripted fixtures, without writing to GitHub or invoking the model.
