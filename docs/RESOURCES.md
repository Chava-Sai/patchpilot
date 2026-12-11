# Free primary learning resources

These are reference materials, not paid-course requirements. Runtime hosting and model compute have separate resource costs.

| Topic | Resource | Use in PatchPilot |
| --- | --- | --- |
| GitHub Apps | [Writing code for a GitHub App](https://docs.github.com/en/apps/creating-github-apps/writing-code-for-a-github-app) | App identity, API usage, webhook and Checks integration |
| Webhook authenticity | [Validating webhook deliveries](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries) | Raw-body HMAC validation |
| Real issue evaluation | [SWE-bench dataset guide](https://github.com/SWE-bench/SWE-bench/blob/main/docs/guides/datasets.md) | Choose a pinned dataset and official evaluation workflow |
| Baseline agent | [mini-SWE-agent](https://mini-swe-agent.com/latest/) | Study a minimal repair agent before extending scope |
| Local inference | [Ollama](https://github.com/ollama/ollama) | Local model service and generation |
| Container runtime | [Colima](https://github.com/abiosoft/colima) | Free local Linux VM and Docker-compatible runtime |
| Local Kubernetes | [kind configuration](https://kind.sigs.k8s.io/docs/user/configuration/) | Local cluster and CNI choices |
| Kubernetes boundaries | [Multi-tenancy](https://kubernetes.io/docs/concepts/security/multi-tenancy/) | Threat model and isolation limits |
| Observability | [OpenTelemetry concepts](https://opentelemetry.io/docs/concepts/observability-primer/) | Future distributed traces beyond local JSON events |
| Browser testing | [Playwright](https://playwright.dev/docs/intro) | Durable behavior and responsive checks |
| Accessible UI | [axe-core](https://github.com/dequelabs/axe-core) | Automated accessibility findings, alongside manual review |

## Design references used

- [Elementor color scheme guide](https://elementor.com/blog/website-color-schemes-guide/): blue/orange palette direction supplied by the owner.
- [Emil Kowalski's skills](https://github.com/emilkowalski/skills): purposeful short motion and interaction details.
- [Impeccable](https://github.com/pbakaus/impeccable): layout, hierarchy, craft and review.
- [Taste skill](https://github.com/Leonxlnx/taste-skill): specific visual direction and real-browser scrutiny, adapted for a working tool rather than a marketing site.

The three requested design skills are installed locally. Figma was suggested but remains unconnected; the owner approved direct implementation from the supplied references. Their image attachments inspired a restrained loading orbit, indeterminate activity bar, and translucent toolbar. The application uses no photographs because the actual patch and tests are its relevant visual content.
