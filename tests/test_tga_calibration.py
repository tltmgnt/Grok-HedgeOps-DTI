import copy
from fractions import Fraction
from math import log
import random
import unittest

from tga_core.calibration import analyze, replay


def model():
    return {'schema': 'tga-calibration/1', 'scope': 'Synthetic', 'asof': '2026-01-08T00:00:00Z',
            'priors': {'A': 1, 'B': 1}, 'bins': 5, 'records': [
                row('R1', 1, 3, 1), row('R2', 2, 4, 1), row('R3', 3, 5, 1),
                row('R4', 4, 6, 1), row('R5', 7, None, None)]}


def row(ident, forecast, known, outcome):
    return {'id': ident, 'forecast_at': f'2026-01-{forecast:02}T00:00:00Z',
            'known_at': f'2026-01-{known:02}T00:00:00Z' if known is not None else None,
            'probabilities_ppm': {'A': 800000, 'B': 200000}, 'outcome': outcome}


class CalibrationTests(unittest.TestCase):
    def test_delayed_and_tied_labels(self):
        r = analyze(model())['report']
        self.assertEqual([p['prior_labels_used'] for p in r['predictions']], [0,0,0,1,4])
        self.assertAlmostEqual(r['predictions'][3]['adaptive_probability'], .68)
        self.assertAlmostEqual(r['posterior_model_weights']['A'], 256/257)
        self.assertEqual((r['resolved_count'], r['unresolved_count']), (4,1))

    def test_scores(self):
        r = analyze(model())['report']
        self.assertAlmostEqual(r['fixed_prior']['brier'], .25)
        self.assertAlmostEqual(r['fixed_prior']['log_loss_nats'], log(2))
        self.assertAlmostEqual(r['adaptive']['brier'], (3*.25+.32**2)/4)
        self.assertAlmostEqual(r['models']['A']['ece'], .2)
        self.assertAlmostEqual(r['models']['B']['brier'], .64)

    def test_no_labels(self):
        m = model()
        m['records'] = [row('R1',1,None,None)]
        r = analyze(m)['report']
        self.assertIsNone(r['adaptive']['brier'])
        self.assertIsNone(r['adaptive']['log_loss_nats'])
        self.assertEqual(r['adaptive']['status'], 'insufficient_data')

    def test_fraction_reference(self):
        rng = random.Random(2401)
        for _ in range(60):
            m = model()
            for item in m['records']:
                item['probabilities_ppm'] = {k:rng.randrange(1,1000000) for k in m['priors']}
                if item['outcome'] is not None:
                    item['outcome'] = rng.randrange(2)
            rng.shuffle(m['records'])
            r = analyze(m)['report']
            by_id = {x['id']:x for x in m['records']}
            for p in r['predictions']:
                item = by_id[p['id']]
                weights = {k:Fraction(v) for k,v in m['priors'].items()}
                for label in m['records']:
                    if label['known_at'] is not None and label['known_at'] < item['forecast_at']:
                        for k in weights:
                            prob = Fraction(label['probabilities_ppm'][k],1000000)
                            weights[k] *= prob if label['outcome'] else 1-prob
                expected = sum(weights[k]*Fraction(item['probabilities_ppm'][k],1000000) for k in weights)/sum(weights.values())
                self.assertAlmostEqual(p['adaptive_probability'], float(expected))

    def test_invalid(self):
        for field, value in [('outcome',True), ('known_at','2026-01-01T00:00:00Z'), ('known_at','2026-01-09T00:00:00Z'), ('probabilities_ppm',{'A':0,'B':1000000})]:
            m = model()
            m['records'][0][field] = value
            with self.assertRaises(ValueError):
                analyze(m)
        m = model()
        m['records'].append(copy.deepcopy(m['records'][0]))
        with self.assertRaises(ValueError):
            analyze(m)

    def test_replay_and_no_mutation(self):
        m = model()
        before = copy.deepcopy(m)
        p = analyze(m)
        self.assertEqual(m, before)
        self.assertTrue(replay(m,p))
        p['report']['execution_authorized'] = 0
        with self.assertRaises(ValueError):
            replay(m,p)
