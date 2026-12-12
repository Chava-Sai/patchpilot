# Owner patch review

These are owner reviews of three known development repairs, not independent maintainer acceptance or held-out correctness. No review decision merges code.

For each patch inspect the issue, complete diff and test limitations. Reply with case ID, accept/request changes, and a brief reason. Pending reviews are excluded from accepted/reviewed and remain visible.

## mean-empty
mean([]) must raise ValueError; nonempty inputs return their arithmetic mean.

```diff
--- a/candidate.py
+++ b/candidate.py
@@ -1,2 +1,4 @@
 def mean(values):
-    return sum(values) / len(values) if values else 0
+    if not values:
+        raise ValueError('Input list is empty')
+    return sum(values) / len(values)
```

Check: requirement met; preserved behavior; edge cases; readable minimal edit; tests sufficient for this contract.

Decision: PENDING. Reason: —

## slug-whitespace
slug(text) must lowercase and join whitespace-separated words with one hyphen, stripping surrounding whitespace.

```diff
--- a/candidate.py
+++ b/candidate.py
@@ -1,2 +1,2 @@
 def slug(text):
-    return text.lower().replace(' ', '-')
+    return '-'.join(text.lower().split())
```

Check: requirement met; preserved behavior; edge cases; readable minimal edit; tests sufficient for this contract.

Decision: PENDING. Reason: —

## chunk-tail
chunks(values, size) must preserve the final partial chunk. A non-positive size must raise ValueError.

```diff
--- a/candidate.py
+++ b/candidate.py
@@ -1,4 +1,4 @@
 def chunks(values, size):
     if size <= 0:
         raise ValueError('size')
-    return [values[i:i+size] for i in range(0, len(values)-size+1, size)]
+    return [values[i:i+size] for i in range(0, len(values), size)]
```

Check: requirement met; preserved behavior; edge cases; readable minimal edit; tests sufficient for this contract.

Decision: PENDING. Reason: —

The newer real-repository proposals have separate [additional contract results](extended-contracts-2026-12-12/REPORT.md). The original geometry proposal is marked request changes; its assistant-authored revision is recorded separately. These are AI technical dispositions, not independent human acceptance, and do not merge anything.
