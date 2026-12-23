"""Choose regression checks using only the base commit and source diff."""
import ast
from collections import Counter
from pathlib import PurePosixPath
import re
import subprocess

from patchpilot.repository_agent import terms, parse_source


def probe_allowed(source):
    """Limit the syntax of probes. Isolation is still mandatory."""
    if not isinstance(source, str) or len(source) > 1400:
        return False
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return False
    if not tree.body or not isinstance(tree.body[-1], ast.Assert):
        return False
    bound = {'abs', 'len', 'str', 'repr', 'list', 'tuple', 'set', 'int', 'float',
             'sorted', 'sum', 'isinstance', 'range', 'all', 'any', 'bool', 'round'}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            if (node.level or not re.fullmatch(r'sympy(?:\.[a-zA-Z]\w*)*', node.module or '')
                    or any(a.name.startswith('_') or a.name == '*' for a in node.names)):
                return False
            bound.update(a.asname or a.name for a in node.names)
        elif isinstance(node, (ast.Assign, ast.Assert)):
            for child in ast.walk(node):
                if isinstance(child, (ast.Lambda, ast.NamedExpr, ast.Await, ast.Yield)):
                    return False
                if isinstance(child, ast.Attribute) and child.attr.startswith('_'):
                    return False
                if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Load) and child.id not in bound:
                    return False
            bound.update(c.id for c in ast.walk(node)
                         if isinstance(c, ast.Name) and isinstance(c.ctx, ast.Store))
        else:
            return False
    return True


def test_sources(directory, commit):
    git = ['git', '--git-dir', str(directory)]
    tree = subprocess.check_output(git + ['ls-tree', '-rlz', commit, 'sympy/'])
    entries = []
    for row in tree.split(b'\0'):
        if not row:
            continue
        meta, path = row.split(b'\t', 1)
        mode, kind, sha, size = meta.split()
        if (mode in (b'100644', b'100755') and kind == b'blob' and int(size) <= 300000
                and re.fullmatch(rb'sympy/[\w/]+/tests/test_\w+\.py', path)):
            entries.append((path.decode(), sha))
    data = subprocess.run(git + ['cat-file', '--batch'], check=True, capture_output=True,
                          input=b''.join(s+b'\n' for _, s in entries), timeout=60).stdout
    cursor = 0
    for path, _ in entries:
        end = data.index(b'\n', cursor)
        size = int(data[cursor:end].split()[2])
        yield path, data[end+1:end+1+size].decode(errors='replace')
        cursor = end+size+2


def select_tests(files, issue, patch, limit=8):
    paths = [PurePosixPath(p) for p in re.findall(r'^--- a/(.+)$', patch, re.M)]
    edits = '\n'.join(line[1:] for line in patch.splitlines() if line[:1] in ('+', '-'))
    names = set(terms(edits))
    query = set(terms(issue))
    candidates = []
    for filename, source in files:
        path = PurePosixPath(filename)
        module = any(path.stem == 'test_'+p.stem for p in paths)
        same = any(path.parent.parent == p.parent for p in paths)
        try:
            tree = parse_source(source)
        except SyntaxError:
            continue
        lines = source.splitlines()
        for fn in tree.body:
            if (not isinstance(fn, ast.FunctionDef) or not fn.name.startswith('test_')
                    or fn.decorator_list or fn.args.args or fn.args.kwonlyargs or fn.args.posonlyargs):
                continue
            text = '\n'.join(lines[fn.lineno-1:fn.end_lineno])
            words = set(terms(text))
            score = (10*module + 4*same + 3*len(words & query)
                     + 2*len(words & names) + 5*len(set(terms(fn.name)) & (query | names)))
            if score:
                candidates.append((-score, filename, fn.name))
    counts = Counter()
    selected = []
    for _, path, name in sorted(candidates):
        if counts[path] < 4 and [path, name] not in selected:
            selected.append([path, name])
            counts[path] += 1
            if len(selected) == limit:
                break
    return selected
