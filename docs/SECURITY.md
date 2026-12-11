# Security boundaries and known limitations

This release supports trusted educational fixtures and controlled local model experiments. It is not a hardened service for arbitrary hostile code.

- Built-in scripted fixture sources alone may use host execution. The public local API accepts fixture IDs and predefined candidate strategies, never source or shell commands.
- AI-generated source requires Docker or Kubernetes. Docker disables networking and uses a non-root user, dropped capabilities, resource limits, and a read-only mount. Kubernetes requires a network plugin that actually enforces its deny policy. A kube-router firewall-only controller now enforces the policy alongside kindnet. A positive control reached a test server while a runner-labeled pod was blocked; raw evidence is in reports/network-policy.json. This test is scoped to its measured destination, not every possible network path.
- Execution containers receive no GitHub credentials, model credentials, host home directories, Docker sockets, or Kubernetes service account tokens.
- Tests live outside the model prompt and reference fixes are excluded. Candidate code and the Python test process still share a runtime. The controlled-language validator now rejects imports, introspection, unknown calls, assignments, decorators, and nested definitions before execution. This blocks the tested test-tampering patterns, but must not be generalized into a sandbox for arbitrary Python. A separate process alone does not solve this; adversarial verification and stronger sandboxing are needed before public use.
- Containers share a host kernel. gVisor or VM isolation, constrained controller RBAC, egress checks, quotas, filesystem output limits, adversarial tests, and isolated build pipelines remain required for hostile workloads.
- Output returned to the UI is truncated; host capture now uses a bounded 64 KB pipe and terminates noisy runners; Docker persistent logging is disabled and Kubernetes log retrieval is limited to 12 KB. Kubernetes node log rotation remains a node configuration responsibility.
- Python's local HTTP server is a development server. It has no multi-user authentication, TLS termination, request rate limits, or durable task worker. Never expose it directly.
- Webhooks use HMAC verification and delivery-ID deduplication. Delivery IDs are not signed by GitHub's payload signature; repository/issue semantic idempotency is additionally needed before executing or publishing external actions. Optional repair queueing is restricted to the allowlisted controlled calculator adapter. The default disables webhook repair execution. Semantic keys prevent repeat execution across changed delivery IDs; the queue is not durable.
- No auto-merge implementation exists. A future App must respect branch protection and cannot treat a prompt as an authorization boundary.

## Public deployment

Vercel receives signed issue notifications and writes only a fixed-owner, fixed-repository label queue using the private App installation. Public pages are read-only and contain curated fixture evidence. The Mac worker makes outbound GitHub requests; no local controller port is exposed. See DEPLOYMENT.md for credentials, queue recovery, limits, and rotation.
