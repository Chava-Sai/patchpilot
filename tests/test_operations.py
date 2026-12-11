import json
import queue
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from patchpilot import server
from patchpilot.control import cancel,requested
from patchpilot.core import attempt
from patchpilot.telemetry import export_trace
from patchpilot.worker import recover

class OperationsTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        p=patch.object(server,'DB',Path(temp.name)/'runs.db');p.start();self.addCleanup(p.stop)
    def test_cancel_is_durable_and_cannot_accept_terminal_work(self):
        server.save({'id':'one','status':'running'})
        cancel('one');self.assertTrue(requested('one'))
        server.save({'id':'one','status':'cancelled'})
        with self.assertRaises(ValueError):cancel('one')
    def test_cancel_prevents_any_execution_and_generation(self):
        with patch('patchpilot.core.execute') as execute:
            result=attempt('mean-empty',should_cancel=lambda:True)
        self.assertEqual(result['status'],'cancelled');execute.assert_not_called()
    def test_recovery_requires_expired_claim_and_preserves_audit(self):
        server.save({'id':'old','status':'running','heartbeat_at':time.time()})
        with server.connect() as con:con.execute('INSERT INTO issue_jobs VALUES (?,?)',('Chava-Sai/patchpilot-sample#5','old'))
        with patch('patchpilot.worker.label') as label:
            with self.assertRaisesRegex(ValueError,'live'):recover(5,'runtime restarted')
            label.assert_not_called()
            server.save({'id':'old','status':'running','heartbeat_at':time.time()-180})
            recover(5,'runtime restarted')
        with server.connect() as con:
            self.assertEqual(con.execute('SELECT count(*) FROM issue_jobs').fetchone()[0],0)
            self.assertEqual(con.execute('SELECT count(*) FROM recovery_audit').fetchone()[0],1)
    def test_verified_work_cannot_be_recovered_into_duplicate_pr(self):
        server.save({'id':'old','status':'ready_for_review'})
        with server.connect() as con:con.execute('INSERT INTO issue_jobs VALUES (?,?)',('Chava-Sai/patchpilot-sample#5','old'))
        with self.assertRaises(ValueError):recover(5,'retry verified attempt')
    def test_otlp_spans_have_parents_timings_and_no_source_or_secrets(self):
        run=attempt('mean-empty');run['candidate_source']='PRIVATE_SOURCE';run['repository']='PRIVATE_REPO'
        data=export_trace(run);spans=data['resourceSpans'][0]['scopeSpans'][0]['spans']
        self.assertEqual(len(spans),5)
        for span in spans[1:]:
            self.assertEqual(span['parentSpanId'],spans[0]['spanId'])
            self.assertGreaterEqual(int(span['endTimeUnixNano']),int(span['startTimeUnixNano']))
        text=json.dumps(data);self.assertNotIn('PRIVATE_SOURCE',text);self.assertNotIn('PRIVATE_REPO',text)

    def test_cancellation_during_final_check_cannot_become_ready(self):
        calls=[]
        def cancellation():
            calls.append(1);return len(calls)>=10
        run=attempt('mean-empty',should_cancel=cancellation)
        self.assertEqual(len(run['events']),4)
        self.assertEqual(run['status'],'cancelled')

    def test_collector_cannot_send_trace_to_external_host(self):
        from patchpilot.telemetry import send_trace
        with self.assertRaises(ValueError):send_trace({},'https://example.com/v1/traces')
