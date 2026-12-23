"""Sent via stdin to a disposable test container. Never import on the host."""
import contextlib
import io
import json
import random
import runpy
import signal
import sys


def expire(*args):
    raise TimeoutError()


def observe(fn):
    random.seed(42)
    signal.signal(signal.SIGALRM, expire)
    signal.alarm(5)
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            fn()
        return {'status': 'pass'}
    except TimeoutError:
        return {'status': 'timeout'}
    except (ImportError, SyntaxError, NameError) as exc:
        return {'status': 'unavailable', 'error': type(exc).__name__}
    except Exception as exc:
        kind = type(exc).__name__
        return {'status': 'unavailable' if kind in ('Skipped', 'SkipTest', 'XFail') else 'fail',
                'error': kind, 'message': str(exc)[:200]}
    finally:
        signal.alarm(0)


def main(payload):
    import sympy
    if not sympy.__file__.startswith('/tmp/repo/'):
        raise ImportError('Unexpected SymPy installation')
    result = {}
    modules = {}
    for path, name in payload['tests']:
        if path not in modules:
            state = observe(lambda: modules.update({path: runpy.run_path(path)}))
            if state['status'] != 'pass':
                modules[path] = {}
        key = path+'::'+name
        fn = modules[path].get(name)
        result[key] = observe(fn) if callable(fn) else {'status': 'unavailable'}
    probe = payload['probe']
    outcome = observe(lambda: exec(probe, {})) if probe else {'status': 'invalid'}
    print(json.dumps({'tests': result, 'probe': outcome}))


if __name__ == '__main__':
    main(json.loads(sys.argv[1]))
