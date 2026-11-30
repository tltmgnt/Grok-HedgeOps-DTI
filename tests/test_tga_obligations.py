import copy
import hashlib
import tempfile
import unittest
from pathlib import Path

from tools import tga_obligations as o

NOW = '2026-11-30T12:00:00Z'
START = '2026-11-01T00:00:00Z'
END = '2026-12-01T00:00:00Z'


def fixture(root):
    (root/'A').write_text('synthetic A',encoding='utf-8')
    sha = hashlib.sha256((root/'A').read_bytes()).hexdigest()
    model = {'schema':'tga-core/1','goal':'G','claims':{
        'A':{'state':'established_external','routes':[]},'B':{'state':'open','routes':[]},
        'C':{'state':'open','routes':[]},'G':{'state':'derived','routes':[['A','B'],['C']]}},
        'evidence':{'A':{'sha256':sha,'source':'A','known_at':START,'expires_at':END}}}
    register = {'schema_version':'tect-evidence-v1','repository':'tltmgnt/Grok-HedgeOps-DTI',
        'canonical_tect':{'repository':'tltmgnt/ResearchOs','runtime':'tect_runtime','version':'0.1.0'},
        'policy_version':'1.0','independent_reproduction_verified':False,'deployment_authorized':False,
        'claims':[{'id':k,'version':1,'statement':k,'scope':'scope','source_ref':k,'limitations':'synthetic only',
                   'assumptions':['synthetic'],'state':'SUPPORTED' if k=='A' else 'UNVERIFIED','dependencies':[],
                   'deployment_authorized':False} for k in ('A','B','C')],
        'evidence':[{'id':'A','claim_id':'A','claim_version':1,'kind':'validation','result':'PASS','actor':'A','source_id':'A',
                     'method':'fixture','group':'A','scope':'scope','assumptions':'synthetic','observed_at':START,'expires_at':END,
                     'artifact_path':'A','sha256':sha}],'reviews':[]}
    return {'topology':{'vertices':['V0','V1','V2','V3'],'matrix':[[0,100,900,100],[100,0,100,900],[900,100,0,100],[100,900,100,0]],
                        'threshold':100,'candidates':[{'id':'C0','edge':['V0','V2'],'cost':2,'obligation':'OB'},
                        {'id':'C1','edge':['V1','V3'],'cost':3,'obligation':'OC'}],'budget':10,'used':1,'reserve':1},
            'review':{'model':model,'events':[],'register':register,'bindings':{'A':{'claim_id':'A','claim_version':1,'scope':'scope','evidence_id':'A'}},'asof':NOW},
            'obligations':{'O'+k:{'premise':k,'claim_id':k,'claim_version':1,'scope':'scope','acceptance':'Scoped validation required',
                                 'falsifier':'Contrary result blocks review'} for k in ('B','C')}}


class ObligationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.q = fixture(self.root)

    def test_joint_and_actual_separation(self):
        r = o.analyze(self.q,self.root)['report']
        self.assertFalse(r['current_goal_supported'])
        self.assertEqual(r['joint'],{'minimum_cost':2,'plans':[['C0']]})
        self.assertEqual(r['semantic_only'],r['joint'])
        self.assertEqual(r['evidence']['report']['native_consistency']['result'],'REGISTER_CONSISTENT_NOT_ASSURED')
        p = next(v for v in r['plans'] if v['candidates']==['C0'])
        self.assertEqual(p['assumed_future_premises'],['B'])
        self.assertEqual(p['newly_supported_claims'],['B','G'])
        for flag in ('obligations_completed','evidence_changed','promotion_authorized','spending_authorized','execution_authorized','provenance_authenticated'):
            self.assertIs(r[flag],False)

    def test_revocation_changes_joint_not_geometry(self):
        before = o.analyze(self.q,self.root)['report']
        self.q['review']['events'].append({'claim':'A','evidence_sha256':self.q['review']['model']['evidence']['A']['sha256'],'known_at':NOW,'kind':'REVOKED'})
        after = o.analyze(self.q,self.root)['report']
        self.assertEqual(before['geometry'],after['geometry'])
        self.assertEqual(after['joint'],{'minimum_cost':3,'plans':[['C1']]})
        self.assertIn('TEMPORALLY_UNAVAILABLE',after['evidence']['report']['blockers']['A'])
        self.q['topology']['budget']=4
        self.assertIsNone(o.analyze(self.q,self.root)['report']['joint']['minimum_cost'])

    def test_valid_geometry_insufficient_semantics(self):
        self.q['review']['model']['claims']['G']['routes']=[['A','B','C']]
        self.q['topology']['budget']=5
        r = o.analyze(self.q,self.root)['report']
        self.assertEqual(r['geometry']['report']['minimum_cost'],2)
        self.assertIsNone(r['joint']['minimum_cost'])

    def test_binding_and_obligation_validation(self):
        for field,value in [('scope','wrong'),('claim_version',True),('claim_id','missing'),('premise','G'),('falsifier','')]:
            q = copy.deepcopy(self.q); q['obligations']['OB'][field]=value
            with self.assertRaises(ValueError):
                o.analyze(q,self.root)
        q = copy.deepcopy(self.q); del q['obligations']['OC']
        with self.assertRaises(ValueError):
            o.analyze(q,self.root)
        q = copy.deepcopy(self.q); q['obligations']['OB']['premise']='A'
        with self.assertRaisesRegex(ValueError,'matching premise binding'):
            o.analyze(q,self.root)

    def test_fail_closed_artifact(self):
        (self.root/'A').write_text('changed')
        with self.assertRaisesRegex(ValueError,'artifact digest mismatch'):
            o.analyze(self.q,self.root)

    def test_replay_and_nonmutation(self):
        before = copy.deepcopy(self.q)
        packet = o.analyze(self.q,self.root)
        self.assertEqual(self.q,before)
        self.assertTrue(o.replay(self.q,packet,self.root))
        packet['report']['obligations_completed']=0
        with self.assertRaises(ValueError):
            o.replay(self.q,packet,self.root)
