import copy
import random
import unittest
from unittest.mock import patch

from tga_core import persistence
from tools import tga_compression as c, tga_stream as s


class StreamTests(unittest.TestCase):
    def test_repeated_frame(self):
        m = c.witness()
        st = s.Stream()
        a,b = st.update(m),st.update(m)
        self.assertEqual(a['result'],persistence.analyze(m))
        self.assertEqual(a['result'],b['result'])
        self.assertEqual(b['recomputed_columns'],0)
        self.assertEqual(b['recomputed_rank_pairs'],0)
        self.assertEqual(a['reused_columns'],0)

    def test_seeded_updates(self):
        rng = random.Random(3701)
        m = c.witness()
        st = s.Stream()
        for i in range(100):
            if i%20==0:
                m = c.corpus()[i//20+2]
            a,b = rng.sample(range(len(m)),2)
            m[a][b] = m[b][a] = rng.choice([0,100,200,300,500,900])
            row = st.update(m)
            self.assertEqual(row['result'],persistence.analyze(m))
            self.assertEqual(row['reused_columns']+row['recomputed_columns'],row['result']['report']['simplices'])

    def test_late_change_and_rank_reuse(self):
        m = c.witness()
        st = s.Stream()
        st.update(m)
        m[0][4] = m[4][0] = 950
        r = st.update(m)
        self.assertGreater(r['reused_columns'],len(m))
        self.assertGreater(r['reused_rank_pairs'],0)
        self.assertGreater(r['recomputed_columns'],0)
        self.assertEqual(r['result'],persistence.analyze(m))

    def test_transaction_and_detachment(self):
        m = c.witness()
        st = s.Stream()
        row = st.update(m)
        row['result']['report']['h1'].clear()
        other = copy.deepcopy(m)
        other[0][1] = other[1][0] = 0
        with patch.object(persistence,'_rank',return_value=0),self.assertRaisesRegex(ValueError,'rank mismatch'):
            st.update(other)
        self.assertEqual(st.update(m)['recomputed_columns'],0)
        self.assertEqual(st.update(m)['result'],persistence.analyze(m))
        with self.assertRaises(ValueError):
            st.update([[True]])
        self.assertEqual(st.update(m)['recomputed_columns'],0)

    def test_optional_exact_and_replay(self):
        q = {'matrices':[c.witness(),c.witness(50)],'verify_exact':False}
        with patch.object(persistence,'analyze',side_effect=AssertionError('unexpected exact call')):
            p = s.analyze(q)
            self.assertTrue(s.replay(q,p))
        q['verify_exact'] = True
        p = s.analyze(q)
        self.assertEqual(p['report']['exact_crosscheck'],'PASS')
        p['report']['execution_authorized'] = 0
        with self.assertRaises(ValueError):
            s.replay(q,p)

    def test_bounds_and_reset(self):
        for q in ({'matrices':[],'verify_exact':False},{'matrices':[[[0]]]*65,'verify_exact':False},{'matrices':[[[0]]],'verify_exact':1}):
            with self.assertRaises(ValueError):
                s.analyze(q)
        st = s.Stream()
        st.update(c.witness())
        r = st.update([[0]])
        self.assertEqual(r['reused_columns'],0)
        self.assertEqual(r['reused_rank_pairs'],0)
        self.assertEqual(r['result'],persistence.analyze([[0]]))
