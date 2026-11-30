import copy
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import tga_inspect as inspector, tga_epistemic as unified, tga_review
from test_tga_epistemic import request
from test_tga_information import xor
import test_tga_provenance as fixture


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.attrs = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attrs.extend(attrs)


class InspectorTests(unittest.TestCase):
    def check(self, q, root=None):
        packet = unified.run(q, root)
        page = inspector.render(q, packet, root)
        self.assertEqual(page, inspector.render(q, packet, root))
        self.assertIn(b'Replay matched at export. Release HOLD.', page)
        self.assertIn(packet['sha256'].encode(), page)
        self.assertIn(b'Complete replayed JSON report', page)
        parser = Tags()
        parser.feed(page.decode())
        self.assertFalse(set(parser.tags) & {'script','iframe','img','link','form','object','embed','a'})
        self.assertFalse(any(k.startswith('on') or k in ('src','href') for k,_ in parser.attrs))
        return page

    def test_all_non_tect_modes(self):
        q = request()
        cases = list(tga_review.examples().values()) + [q, {'mode':'information','model':xor()},
            {'mode':'robust','scenarios':q['scenarios']}, {'mode':'calibration','model':q['model']},
            {'mode':'dependence','model':q['model'],'groups':q['groups']}]
        for case in cases:
            with self.subTest(mode=case['mode']):
                self.check(case)

    def test_tect_artifact_revalidation(self):
        f = fixture.ProvenanceTests('test_native_and_replay')
        f.setUp()
        self.addCleanup(f.doCleanups)
        q = {'mode':'tect','model':f.model,'events':[],'asof':fixture.NOW,'register':f.reg,'bindings':f.bind,'resources':None}
        self.check(q, f.root)
        p = unified.run(q, f.root)
        (f.root/'A').write_text('tampered', encoding='utf-8')
        with self.assertRaises(ValueError):
            inspector.render(q,p,f.root)

    def test_escaped_labels(self):
        q = tga_review.examples()['review']
        q['model']['claims']['A']['label'] = '</td><script>alert(1)</script><img src=x onerror=alert(1)>'
        page = self.check(q)
        self.assertNotIn(b'<script>', page)
        self.assertIn(b'&lt;script&gt;', page)

    def test_mismatch_and_numeric_alias(self):
        q = request()
        packet = unified.run(q)
        bad = copy.deepcopy(packet)
        bad['report']['execution_authorized'] = 0
        with self.assertRaises(ValueError):
            inspector.render(q,bad)
        bad = copy.deepcopy(packet)
        bad['report']['result']['robust']['report']['policy']['worst_net_bits'] += .01
        with self.assertRaises(ValueError):
            inspector.render(q,bad)

    def test_preview_limit(self):
        page = inspector.table('Example', ('Item',), ((i,) for i in range(100)))
        self.assertIn('Showing 32 of 100 rows', page)
        self.assertEqual(page.count('<tr>'), 33)

    def test_cli_exclusive_and_fail_closed(self):
        q = request()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inp, rep, out = root/'request.json', root/'report.json', root/'report.html'
            inp.write_text(json.dumps(q), encoding='utf-8')
            p = unified.run(q)
            rep.write_text(json.dumps(p), encoding='utf-8')
            cmd = [sys.executable,'-m','tools.tga_inspect',str(inp),'--report',str(rep),'--output',str(out)]
            cwd = Path(__file__).resolve().parents[1]
            self.assertEqual(subprocess.run(cmd,cwd=cwd,capture_output=True).returncode,0)
            data = out.read_bytes()
            self.assertNotEqual(subprocess.run(cmd,cwd=cwd,capture_output=True).returncode,0)
            self.assertEqual(out.read_bytes(),data)
            out.unlink()
            p['report']['execution_authorized'] = True
            rep.write_text(json.dumps(p), encoding='utf-8')
            self.assertNotEqual(subprocess.run(cmd,cwd=cwd,capture_output=True).returncode,0)
            self.assertFalse(out.exists())
