# Controlled repair checks

Three known examples exercise the local worker. Each run tested the original for the bug and for existing behavior, requested one repair, then ran both checks against the proposal. The same example and model combinations were retained across development runs. All execution used local resources. The model API charge was $0 per attempt. Hardware and electricity costs are unknown.

| Example | Model | Runner | Initial check | After prompt change | Repeat with saved logs |
| --- | --- | --- | --- | --- | --- |
| Empty mean | Qwen2.5 Coder 3B | Kubernetes | Passed in 16.365 s | Passed in 19.856 s | Passed in 16.440 s |
| Whitespace in slugs | Qwen3.5 9B | Docker | Blocked in 13.861 s | Passed in 18.185 s | Passed in 14.085 s |
| Final partial chunk | Qwen2.5 Coder 7B | Docker | Passed in 6.744 s | Passed in 5.168 s | Passed in 12.369 s |

The first slug response attempted a method outside the allowed subset. The runner rejected it before executing the proposed code. The model now sees the permitted operations directly from the same policy that enforces them. No method was added to that policy. The resulting patch lowercases the input, splits on whitespace and joins words with a single hyphen.

The first two columns of results are transcribed from the development run logs. Their temporary raw files were unavailable on resumption. [The repeat](attempts.json) retains outputs, timings, source hashes, model digests and proposed code. All three repeat runs have the expected failing original reproduction, passing baseline, passing candidate reproduction and passing candidate regression checks. Median elapsed time was 14.085 seconds. Review is pending for each.

For a fresh check, follow the [setup](../../docs/SETUP.md) and [controller instructions](../../docs/DEPLOYMENT.md), install the three local models listed above, and run the following from the repository root. Choose a new output filename for each run.

```sh
python3 scripts/local_model_smoke.py .patchpilot/next-check.json
```

The command runs the controlled examples directly without posting to GitHub. It uses the restricted controller identity for four Kubernetes Jobs. These examples were visible during development. They do not measure comparative model quality, independent acceptance or new held-out accuracy. The [frozen study results](../REPAIR_QUALITY.md) remain unchanged.
