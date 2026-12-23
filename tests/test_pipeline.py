import hashlib
import hmac
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from patchpilot.cases import CASES
from patchpilot.core import attempt
from patchpilot.execution import execute, job_manifest
from patchpilot import server

class PipelineTests(unittest.TestCase):
    def test_correct_patches_preserve_behavior(self):
        for case in CASES:
            with self.subTest(case=case):
                result = attempt(case)
                self.assertEqual(result['status'], 'ready_for_review', result)
                self.assertEqual([x['passed'] for x in result['events']], [False, True, True, True])

    def test_example_only_fixes_are_rejected(self):
        for case in CASES:
            with self.subTest(case=case):
                result = attempt(case, 'regression')
                self.assertEqual(result['status'], 'regression_detected', result)
                self.assertTrue(result['events'][2]['passed'])
                self.assertFalse(result['events'][3]['passed'])

    def test_unchanged_code_is_not_resolved(self):
        for case in CASES:
            self.assertEqual(attempt(case, 'noop')['status'], 'not_resolved')

    def test_generated_code_cannot_run_on_host(self):
        with self.assertRaises(ValueError):
            attempt('mean-empty', 'ollama', 'fixture', 'local-model')
        with self.assertRaises(ValueError):
            execute('print(1)', '', 'fixture')

    def test_runtime_failure_is_not_a_reproduction(self):
        with patch('patchpilot.core.execute', side_effect=RuntimeError('runtime unavailable')):
            result = attempt('mean-empty')
            self.assertEqual(result['status'], 'execution_error')
            self.assertNotIn('regression', result)

    def test_kubernetes_job_has_limits_and_no_token(self):
        spec = job_manifest('test', 'source')['spec']
        self.assertEqual(spec['backoffLimit'], 0)
        self.assertEqual(spec['activeDeadlineSeconds'], 30)
        pod = spec['template']['spec']
        self.assertFalse(pod['automountServiceAccountToken'])
        self.assertTrue(pod['containers'][0]['securityContext']['readOnlyRootFilesystem'])

class WebhookTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = patch.object(server, 'DB', Path(self.temp.name)/'test.sqlite3');self.db.start()
        self.body = json.dumps({'action':'opened','repository':{'full_name':'owner/repo'},'issue':{'number':1}}).encode()
        self.signature = 'sha256=' + hmac.new(b'secret', self.body, hashlib.sha256).hexdigest()
    def tearDown(self):
        self.db.stop();self.temp.cleanup()
    def send(self, **overrides):
        args = dict(body=self.body, signature=self.signature, delivery='delivery1', event='issues', secret='secret', allowed=['owner/repo']);args.update(overrides)
        return server.webhook(**args)
    def test_tampered_body_rejected(self):
        self.assertEqual(self.send(body=self.body+b' ')[0], 401)
    def test_missing_configuration_fails_closed(self):
        self.assertEqual(self.send(secret='')[0], 503)
        self.assertEqual(self.send(allowed=[])[0], 403)
    def test_delivery_is_idempotent(self):
        self.assertEqual(self.send()[1]['status'], 'received')
        self.assertEqual(self.send()[1]['status'], 'duplicate')
        self.assertFalse(self.send()[1]['repair_started'])
    def test_other_events_ignored(self):
        self.assertEqual(self.send(event='ping')[1]['status'], 'ignored')

class ResponseTests(unittest.TestCase):
    def test_disconnect_while_writing_headers_or_body(self):
        for when in ('end_headers', 'write'):
            handler = Mock(close_connection=False)
            operation = handler.end_headers if when == 'end_headers' else handler.wfile.write
            operation.side_effect = ConnectionResetError if when == 'end_headers' else BrokenPipeError
            server.Handler.respond(handler, 200, {'ok': True})
            self.assertTrue(handler.close_connection)
            handler.send_response.assert_called_once_with(200)

    def test_other_response_errors_still_surface(self):
        handler = Mock()
        handler.wfile.write.side_effect = OSError('unknown write error')
        with self.assertRaisesRegex(OSError, 'unknown write error'):
            server.Handler.respond(handler, 200, {'ok': True})


class HttpTests(unittest.TestCase):
    def setUp(self):
        import threading
        self.http = server.ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        self.thread = threading.Thread(target=self.http.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.http.shutdown()
        self.http.server_close()
        self.thread.join()

    def test_foreign_host_is_rejected(self):
        import http.client
        client = http.client.HTTPConnection('127.0.0.1', self.http.server_port)
        client.request('GET', '/api/state', headers={'Host': 'attacker.example'})
        self.assertEqual(client.getresponse().status, 403)
        client.close()

    def test_mutation_requires_session_token(self):
        import http.client
        client = http.client.HTTPConnection('127.0.0.1', self.http.server_port)
        client.request('POST', '/api/attempt', body='{}', headers={'Content-Type': 'application/json'})
        self.assertEqual(client.getresponse().status, 403)
        client.close()

if __name__ == '__main__':
    unittest.main()
