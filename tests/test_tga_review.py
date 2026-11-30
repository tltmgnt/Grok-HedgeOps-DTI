import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import test_tga_provenance as fixture
from tools.tga_review import build, canonical, digest, examples, read_json, replay, run, write_new


class ReviewTests(unittest.TestCase):
    def test_pipeline(self):
        request = examples()['review']
        before = copy.deepcopy(request)
        packet = run(request)
        result = packet['report']['result']
        self.assertEqual(result['exact']['report']['minimal_completion_sets'], [['A'], ['B']])
        self.assertEqual(result['plan']['report']['pareto_frontier'][0]['tasks'], ['A', 'Review'])
        self.assertEqual(request, before)
        self.assertTrue(replay(request, packet))

    def test_tect(self):
        f = fixture.ProvenanceTests('test_native_and_replay')
        f.setUp()
        self.addCleanup(f.doCleanups)
        request = {'mode': 'tect', 'model': f.model, 'events': [], 'asof': fixture.NOW,
                   'register': f.reg, 'bindings': f.bind, 'resources': None}
        with self.assertRaises(ValueError):
            run(request)
        self.assertEqual(run(request, f.root)['report']['result']['exact']['report']['minimal_completion_sets'], [[]])
        (f.root / 'A').write_text('tampered', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'artifact digest mismatch'):
            run(request, f.root)

    def test_diagnostics(self):
        e = examples()
        self.assertEqual(run(e['structural'])['report']['result']['diagnostic']['report']['minimum_exact_order'], 3)
        self.assertEqual(run(e['persistence'])['report']['result']['diagnostic']['report']['h1'], [{'birth': 1, 'death': 2}])

    def test_type_tampering(self):
        request = examples()['review']
        p = run(request)
        p['report']['execution_authorized'] = 0
        with self.assertRaises(ValueError):
            replay(request, p)
        p = run(request)
        p['report']['result']['exact']['report']['assignments_evaluated'] = 4.0
        with self.assertRaises(ValueError):
            replay(request, p)

    def test_invalid_json_and_modes(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'input.json'
            for content in ('{"a":1,"a":2}', '{"a":NaN}', 'x'*100):
                path.write_text(content, encoding='utf-8')
                with self.assertRaises(ValueError):
                    read_json(path, 80)
        with self.assertRaises(ValueError):
            run({'mode': 'unknown'})
        with self.assertRaises(ValueError):
            run(dict(examples()['review'], extra=True))

    def test_archive_and_exclusive_publish(self):
        data = build()
        self.assertEqual(data, build())
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            manifest = json.loads(archive.read('manifest.json'))
            self.assertEqual(manifest['release_disposition'], 'HOLD')
            self.assertEqual(set(archive.namelist()), set(manifest['files']) | {'manifest.json'})
            for name, row in manifest['files'].items():
                self.assertEqual(digest(archive.read(name)), row['sha256'])
            for name, request in examples().items():
                self.assertTrue(replay(request, json.loads(archive.read(name+'-report.json'))))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'release.zip'
            write_new(path, data)
            with self.assertRaises(FileExistsError):
                write_new(path, b'not a release')
            self.assertEqual(path.read_bytes(), data)
            self.assertEqual(list(Path(d).iterdir()), [path])


if __name__ == '__main__':
    unittest.main()
