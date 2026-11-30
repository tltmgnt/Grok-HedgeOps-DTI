"""Loopback HTTP integration tests using explicitly trusted native source."""
import copy
import http.client
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import threading
import time
import unittest
from http.server import HTTPServer

SOURCE = Path(__file__).resolve().parents[1] / 'tools' / 'tga_workbench.py'
spec = importlib.util.spec_from_file_location('tga_workbench', SOURCE)
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)


@unittest.skipUnless(os.environ.get('MATHOS_CHECKOUT'), 'Set MATHOS_CHECKOUT to trusted native source')
class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(os.environ['MATHOS_CHECKOUT']).resolve()
        sys.path.insert(0, str(root))
        cls.addClassCleanup(sys.path.remove, str(root))
        from mathos.proof_analysis import gap_analysis, tga_level6, tga_engine
        from mathos import tga_theorem
        engine = (gap_analysis, tga_level6, tga_engine, tga_theorem)
        if any(not Path(m.__file__).resolve().is_relative_to(root) for m in engine):
            raise ValueError('Unexpected native module location')
        cls.server = HTTPServer(('127.0.0.1', 0), w.handler(engine, 0))
        cls.port = cls.server.server_port
        cls.server.RequestHandlerClass = w.handler(engine, cls.port)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.thread.join, 5)
        cls.addClassCleanup(cls.server.shutdown)
        cls.host = f'127.0.0.1:{cls.port}'
        cls.origin = 'http://' + cls.host
        cls.model = {'schema': 1, 'goal': 'T', 'claims': {
            'A': {'state': 'open', 'routes': []}, 'B': {'state': 'open', 'routes': []},
            'T': {'state': 'derived', 'routes': [['A'], ['B']]}}}

    def request(self, path, data=None, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=8)
        try:
            if data is None:
                conn.request('GET', path, headers=headers or {})
            else:
                conn.request('POST', path, data, headers={'Origin': self.origin,
                             'Content-Type': 'application/json', **(headers or {})})
            r = conn.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            conn.close()

    def raw(self, headers, body=b'', close_write=False):
        with socket.create_connection(('127.0.0.1', self.port), timeout=8) as sock:
            sock.sendall(('POST /api/analyze HTTP/1.1\r\n' + '\r\n'.join(headers) + '\r\n\r\n').encode('ascii') + body)
            if close_write:
                sock.shutdown(socket.SHUT_WR)
            r = http.client.HTTPResponse(sock)
            r.begin()
            return r.status, r.read()

    def post(self, path, model):
        status, _, body = self.request(path, json.dumps(model).encode())
        return status, json.loads(body)

    def test_get_endpoints_and_security_headers(self):
        status, headers, body = self.request('/')
        self.assertEqual(status, 200)
        self.assertEqual(body, w.PAGE.read_bytes())
        self.assertEqual(headers['Cache-Control'], 'no-store')
        self.assertEqual(headers['X-Content-Type-Options'], 'nosniff')
        self.assertIn("frame-ancestors 'none'", headers['Content-Security-Policy'])
        self.assertEqual(len(json.loads(self.request('/api/presets')[2])), 7)
        self.assertEqual(self.request('/missing')[0], 404)

    def test_origin_and_host_are_exact_and_single(self):
        body = json.dumps(self.model).encode()
        for headers in ({'Origin': 'http://localhost:' + str(self.port)},
                        {'Origin': 'null'}, {'Host': 'example.invalid'}):
            self.assertEqual(self.request('/api/analyze', body, headers)[0], 403)
        base = [f'Host: {self.host}', f'Origin: {self.origin}', 'Content-Type: application/json', f'Content-Length: {len(body)}']
        for extra in (f'Host: {self.host}', f'Origin: {self.origin}'):
            self.assertEqual(self.raw(base + [extra], body)[0], 403)

    def test_ambiguous_or_excessive_framing_rejected(self):
        base = [f'Host: {self.host}', f'Origin: {self.origin}', 'Content-Type: application/json']
        for extra in (['Content-Length: 2', 'Content-Length: 2'],
                      ['Content-Length: 2', 'Transfer-Encoding: chunked'],
                      ['Content-Length: 2', 'Expect: 100-continue'],
                      ['Content-Length: +2'], ['Content-Length: 524289'],
                      ['Content-Length: 2', 'Content-Type: application/json'], []):
            with self.subTest(extra=extra):
                self.assertEqual(self.raw(base + extra, b'{}')[0], 400)

    def test_malformed_json_and_unicode_rejected(self):
        for body in (b'{"schema":1,"schema":1}', b'{"x":NaN}', b'{"x":1e999}',
                     b'{"x":"\\ud800"}', b'{"x":"\xff"}', b'{'):
            with self.subTest(body=body):
                status, _, raw = self.request('/api/analyze', body)
                self.assertEqual(status, 400)
                self.assertIn('error', json.loads(raw))

    def test_native_analysis_replay_and_tampering(self):
        status, report = self.post('/api/analyze', self.model)
        self.assertEqual(status, 200)
        self.assertEqual(report['packet']['minimal_completion_sets'], [['A'], ['B']])
        self.assertEqual(report['packet']['minimal_blocking_sets'], [['A', 'B']])
        self.assertEqual(report['packet']['finite_oracle']['assignments_checked'], 4)
        status, replay = self.post('/api/verify', {'model': self.model, 'report': report})
        self.assertEqual(status, 200)
        self.assertTrue(replay['replay']['reproduced'])
        bad = copy.deepcopy(report)
        bad['execution_authorized'] = 0
        self.assertEqual(self.post('/api/verify', {'model': self.model, 'report': bad})[0], 400)
        changed = copy.deepcopy(self.model)
        changed['claims']['A']['label'] = 'Changed'
        self.assertEqual(self.post('/api/verify', {'model': changed, 'report': report})[0], 400)

    def test_graph_and_resource_limits(self):
        for routes in ([['T']], [['Missing']]):
            model = copy.deepcopy(self.model)
            model['claims']['T']['routes'] = routes
            self.assertEqual(self.post('/api/analyze', model)[0], 400)
        model = copy.deepcopy(self.model)
        for i in range(11):
            model['claims'][f'X{i}'] = {'state': 'open', 'routes': []}
        self.assertEqual(self.post('/api/analyze', model)[0], 400)

    def test_truncated_body(self):
        headers = [f'Host: {self.host}', f'Origin: {self.origin}', 'Content-Type: application/json', 'Content-Length: 20']
        self.assertEqual(self.raw(headers, b'{}', close_write=True)[0], 400)
        self.assertEqual(self.request('/api/presets')[0], 200)

    def test_body_deadline_and_service_recovery(self):
        headers = [f'Host: {self.host}', f'Origin: {self.origin}', 'Content-Type: application/json', 'Content-Length: 20']
        start = time.monotonic()
        self.assertEqual(self.raw(headers, b'{')[0], 408)
        self.assertLess(time.monotonic() - start, w.REQUEST_TIMEOUT + 2)
        self.assertEqual(self.request('/api/presets')[0], 200)


if __name__ == '__main__':
    unittest.main()
