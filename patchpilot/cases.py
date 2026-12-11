"""Versioned educational fixtures. These are NOT SWE-bench tasks."""
CASES = {
    "mean-empty": {
        "title": "Empty averages silently return zero",
        "issue": "mean([]) must raise ValueError; nonempty inputs return their arithmetic mean.",
        "source": "def mean(values):\n    return sum(values) / len(values) if values else 0\n",
        "fixed": "def mean(values):\n    if not values:\n        raise ValueError('empty input')\n    return sum(values) / len(values)\n",
        "regression": "def mean(values):\n    raise ValueError('empty input')\n",
        "reproduction": "with self.assertRaises(ValueError):\n            module.mean([])",
        "regressions": ["self.assertEqual(module.mean([2, 4]), 3)", "self.assertEqual(module.mean([-2, 2]), 0)", "self.assertEqual(module.mean([5]), 5)"],
    },
    "slug-whitespace": {
        "title": "Repeated spaces produce broken slugs",
        "issue": "slug(text) must lowercase and join whitespace-separated words with one hyphen, stripping surrounding whitespace.",
        "source": "def slug(text):\n    return text.lower().replace(' ', '-')\n",
        "fixed": "def slug(text):\n    return '-'.join(text.lower().split())\n",
        "regression": "def slug(text):\n    return 'hello-world'\n",
        "reproduction": "self.assertEqual(module.slug('  Hello   World  '), 'hello-world')",
        "regressions": ["self.assertEqual(module.slug('Patch Pilot'), 'patch-pilot')", "self.assertEqual(module.slug(''), '')", "self.assertEqual(module.slug('Hello'), 'hello')"],
    },
    "chunk-tail": {
        "title": "Chunking drops the final partial batch",
        "issue": "chunks(values, size) must preserve the final partial chunk. A non-positive size must raise ValueError.",
        "source": "def chunks(values, size):\n    if size <= 0:\n        raise ValueError('size')\n    return [values[i:i+size] for i in range(0, len(values)-size+1, size)]\n",
        "fixed": "def chunks(values, size):\n    if size <= 0:\n        raise ValueError('size')\n    return [values[i:i+size] for i in range(0, len(values), size)]\n",
        "regression": "def chunks(values, size):\n    return [values[i:i+size] for i in range(0, len(values), size)]\n",
        "reproduction": "self.assertEqual(module.chunks([1, 2, 3], 2), [[1, 2], [3]])",
        "regressions": ["self.assertEqual(module.chunks([1, 2, 3, 4], 2), [[1, 2], [3, 4]])", "self.assertEqual(module.chunks([], 2), [])", "with self.assertRaises(ValueError):\n            module.chunks([1], -1)"],
    },
}
