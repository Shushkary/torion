"""TORION MATRIX: executable reference for selected contracts, not production or medical software.
Python standard library only. Run: python TORION_MATRIX_kernel_reference_v0_2.py
"""
from decimal import Decimal as D, localcontext
from dataclasses import dataclass
from hashlib import sha256
from enum import Enum
from pathlib import Path
import json, math, unittest


def dec(value):
    if not isinstance(value, str):
        raise ValueError('decimal string required')
    d = D(value)
    if not d.is_finite():
        raise ValueError('nonfinite')
    return d


class IntervalPolicy(str, Enum):
    BOTH='BOTH'; ULN_ONLY='ULN_ONLY'; LLN_ONLY='LLN_ONLY'

class Mode(str, Enum):
    INFORMATIONAL='INFORMATIONAL'; RESEARCH='RESEARCH'; CLINICAL='CLINICAL'

def classify(value, lo, hi, *, verified=True, quality_ok=True, comparator='=', policy=IntervalPolicy.BOTH):
    if value is None: return 'MISSING'
    if not verified or not quality_ok: return 'BLOCKED'
    policy=IntervalPolicy(policy)
    if policy is IntervalPolicy.BOTH and (lo is None or hi is None): return 'INDETERMINATE'
    if policy is IntervalPolicy.ULN_ONLY and hi is None: return 'INDETERMINATE'
    if policy is IntervalPolicy.LLN_ONLY and lo is None: return 'INDETERMINATE'
    if comparator not in ('=','<','>'): raise ValueError('unknown comparator')
    if comparator != '=':
        x=dec(value)
        if comparator == '<' and policy is IntervalPolicy.ULN_ONLY and x <= dec(hi): return 'IN_RANGE'
        if comparator == '>' and policy is IntervalPolicy.LLN_ONLY and x >= dec(lo): return 'IN_RANGE'
        return 'INDETERMINATE'
    x=dec(value); l=dec(lo) if lo is not None else None; h=dec(hi) if hi is not None else None
    if l is not None and h is not None and l > h: raise ValueError('reversed interval')
    return 'LOW' if policy is not IntervalPolicy.ULN_ONLY and x < l else 'HIGH' if policy is not IntervalPolicy.LLN_ONLY and x > h else 'IN_RANGE'


def relative_low(value, lower):
    x, l = map(dec, (value, lower))
    if not (l > 0 and x < l):
        return None
    with localcontext() as ctx:
        ctx.prec = 34
        return (x-l)*100/l


def mg_l_to_mmol_l(value, molar_mass):
    x, m = map(dec, (value, molar_mass))
    if x < 0 or m <= 0:
        raise ValueError('domain')
    with localcontext() as ctx:
        ctx.prec = 34
        return x/m


def fingerprint(payload):
    # Contract subset: keys/strings/ints/bools/null only; arrays ordered by caller.
    def validate(x):
        if isinstance(x, dict):
            if not all(isinstance(k, str) for k in x):
                raise ValueError('nonstring key')
            for v in x.values(): validate(v)
        elif isinstance(x, list):
            for v in x: validate(v)
        elif x is not None and type(x) not in (str,int,bool):
            raise ValueError('unsupported canonical type')
    validate(payload)
    return sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False,
                             separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def deduplicate(items):
    # Items are already scoped to a single tenant and verified source identity.
    seen = {}
    for key, digest in items:
        if key in seen and seen[key] != digest:
            raise ValueError('conflict: quarantine or explicit supersession')
        seen[key] = digest
    return sorted(seen.items())


def rcv(cva, cvi):
    if not all(math.isfinite(x) and x >= 0 for x in (cva,cvi)):
        raise ValueError('invalid CV')
    return 1.96*math.sqrt(2)*math.hypot(cva,cvi)


def rmssd(nn_ms, *, accepted):
    # A validated external signal-quality policy must set accepted.
    if not accepted or len(nn_ms) < 2:
        return None
    if not all(math.isfinite(x) and x > 0 for x in nn_ms):
        raise ValueError('invalid NN')
    return math.sqrt(sum((b-a)**2 for a,b in zip(nn_ms,nn_ms[1:]))/(len(nn_ms)-1))


def scalar_update(mu, p, q, r, observation):
    # A.30, random walk in one observable, validated comparable series only.
    if not all(math.isfinite(v) for v in (mu,p,q,r)) or p < 0 or q < 0 or r <= 0:
        raise ValueError('invalid model parameters')
    pred = p+q
    if observation is None:
        return mu,pred
    if not math.isfinite(observation):
        raise ValueError('invalid observation')
    gain = pred/(pred+r)
    return mu+gain*(observation-mu), pred*r/(pred+r)


@dataclass(frozen=True)
class Release:
    candidate: str
    checked_digest: str
    author: str
    reviewer: str
    approver: str
    k_pass: bool
    tests_pass: bool
    backup_restored: bool
    expected_active: str


def release_allowed(req, active):
    # Necessary conditions only: production verifies signatures, role competence,
    # revocation, actual review evidence, K version and atomic compare-and-swap.
    return (bool(req.candidate) and req.candidate == req.checked_digest and
            len({req.author,req.reviewer,req.approver}) == 3 and
            all((req.author,req.reviewer,req.approver)) and
            req.k_pass and req.tests_pass and req.backup_restored and
            req.expected_active == active)


class ReferenceTests(unittest.TestCase):
    def test_bounds(self):
        for x, want in [('0.9','LOW'),('1','IN_RANGE'),('2','IN_RANGE'),('2.1','HIGH')]:
            self.assertEqual(classify(x,'1','2'),want)
    def test_missing(self): self.assertEqual(classify(None,'1','2'),'MISSING')
    def test_unverified(self): self.assertEqual(classify('1','1','2',verified=False),'BLOCKED')
    def test_quality(self): self.assertEqual(classify('1','1','2',quality_ok=False),'BLOCKED')
    def test_censored(self): self.assertEqual(classify('1','1','2',comparator='<'),'INDETERMINATE')
    def test_no_interval(self): self.assertEqual(classify('1',None,'2'),'INDETERMINATE')
    def test_reversed(self):
        with self.assertRaises(ValueError): classify('1','2','1')
    def test_nonfinite(self):
        with self.assertRaises(ValueError): classify('NaN','1','2')
    def test_no_float(self):
        with self.assertRaises(ValueError): dec(1.1)
    def test_low(self): self.assertEqual(relative_low('52.99','58.07').quantize(D('.01')),D('-8.75'))
    def test_zero_ref(self): self.assertIsNone(relative_low('-1','0'))
    def test_molar(self):
        self.assertEqual(mg_l_to_mmol_l('52.99','24.305').quantize(D('.0001')),D('2.1802'))
        self.assertEqual(mg_l_to_mmol_l('3219.85','39.0983').quantize(D('.0001')),D('82.3527'))
    def test_hash_order(self): self.assertEqual(fingerprint({'a':'1','b':2}),fingerprint({'b':2,'a':'1'}))
    def test_hash_changed(self): self.assertNotEqual(fingerprint({'a':'1'}),fingerprint({'a':'1.1'}))
    def test_hash_float(self):
        with self.assertRaises(ValueError): fingerprint({'a':1.1})
    def test_dup(self): self.assertEqual(deduplicate([('a','1'),('a','1')]),[('a','1')])
    def test_conflict(self):
        with self.assertRaises(ValueError): deduplicate([('a','1'),('a','2')])
    def test_rcv(self): self.assertAlmostEqual(rcv(.03,.05),1.96*math.sqrt(2*(.03**2+.05**2)),14)
    def test_bad_cv(self):
        with self.assertRaises(ValueError): rcv(-.03,.05)
    def test_rmssd(self): self.assertEqual(rmssd([800,820,800],accepted=True),20)
    def test_rmssd_reject(self): self.assertIsNone(rmssd([800,820,800],accepted=False))
    def test_kalman(self):
        mu,p = scalar_update(10,4,1,5,12)
        self.assertEqual((mu,p),(11,2.5))
        # Independent precision-weighted posterior for prior N(10,5), observation N(12,5)
        self.assertEqual((mu,p),((10/5+12/5)/(1/5+1/5),1/(1/5+1/5)))
    def test_kalman_gap(self): self.assertEqual(scalar_update(10,4,1,5,None),(10,5))
    def test_kalman_zero_r(self):
        with self.assertRaises(ValueError): scalar_update(10,4,1,0,12)
    def test_release(self): self.assertTrue(release_allowed(Release('h','h','a','v','u',True,True,True,'old'),'old'))
    def test_release_self(self): self.assertFalse(release_allowed(Release('h','h','a','a','u',True,True,True,'old'),'old'))
    def test_release_k(self): self.assertFalse(release_allowed(Release('h','h','a','v','u',False,True,True,'old'),'old'))
    def test_release_race(self): self.assertFalse(release_allowed(Release('h','h','a','v','u',True,True,True,'old'),'new'))
    def test_release_hash(self): self.assertFalse(release_allowed(Release('h','x','a','v','u',True,True,True,'old'),'old'))
    def test_release_backup(self): self.assertFalse(release_allowed(Release('h','h','a','v','u',True,True,False,'old'),'old'))
    def test_release_test_failure(self): self.assertFalse(release_allowed(Release('h','h','a','v','u',True,False,True,'old'),'old'))

# A10: reference subset. In production, isolate research indices from personal API.
# No clinical thresholds, diagnoses, dietary prescriptions or auto orders.
from decimal import DecimalException, Context, ROUND_HALF_EVEN

LIVER_FIELDS = ('ALT','AST','ALP','GGT','BIL_TOTAL','BIL_DIRECT','ALBUMIN','INR','PLT')
LIVER_UNITS = {'ALT':'U/L','AST':'U/L','ALP':'U/L','GGT':'U/L',
               'BIL_TOTAL':'umol/L','BIL_DIRECT':'umol/L','ALBUMIN':'g/L',
               'INR':'1','PLT':'10^9/L'}

@dataclass(frozen=True)
class LiverObservation:
    id: str
    subject: str
    episode: str
    analyte: str
    matrix: str
    unit: str
    value: str | None
    uln: str | None = None
    verified: bool = False
    quality_ok: bool = False
    comparator: str = '='


def author_claim_route(claim_id, mode, action):
    """Necessary gate for the AW corpus, never an authorization service.
    Caller cannot promote a claim by supplying a new evidence status.
    """
    if (claim_id in tuple(f'AW{i:02}' for i in range(1,9)) and
            mode == 'RESEARCH' and action in ('READ_ATTRIBUTED','PROPOSE_QUESTION')):
        return 'R_ONLY'
    return 'BLOCKED'


def _accepted_liver(o):
    matrices = ('whole_blood',) if o.analyte == 'PLT' else (('plasma',) if o.analyte == 'INR' else ('serum','plasma'))
    if (not all(isinstance(s,str) and s.strip() for s in (o.id,o.subject,o.episode)) or
            o.analyte not in LIVER_UNITS or o.unit != LIVER_UNITS[o.analyte] or
            o.matrix not in matrices or o.verified is not True or o.quality_ok is not True or
            o.comparator != '=' or o.value is None):
        return False
    try:
        return dec(o.value) >= 0
    except (ValueError, DecimalException):
        return False


def liver_coverage(observations, *, subject, episode):
    """Coverage of selected reference analytes, not a medical panel recommendation.
    Reject cross-episode input; do not silently select conflicting observations.
    """
    if not subject or not episode:
        raise ValueError('missing scope')
    by = {a: [] for a in LIVER_FIELDS}
    seen = {}
    for o in observations:
        if o.subject != subject or o.episode != episode:
            raise ValueError('scope mismatch')
        if o.id in seen:
            if seen[o.id] != o:
                raise ValueError('conflicting primary observation')
            continue
        seen[o.id] = o
        if o.analyte in by:
            by[o.analyte].append(o)
    return {a: ('NOT_MEASURED' if not group else 'CONFLICT' if len(group)>1 else
                'AVAILABLE' if _accepted_liver(group[0]) else 'BLOCKED')
            for a,group in by.items()}


def research_liver_index(kind, observations, *, mode, subject, episode,
                         context, age_years=None, acute_illness=None):
    """Pure reference arithmetic; context flags must be verified upstream.
    Only synthetic or authorized research records. Never use as clinical advice.
    """
    def refusal(reason):
        return {'status':'BLOCKED','reason':reason,'value':None}
    if mode != 'RESEARCH':
        return refusal('MODE')
    if kind not in ('R_FACTOR','FIB4'):
        return refusal('UNKNOWN_INDEX')
    if kind == 'R_FACTOR' and context != 'VERIFIED_INJURY_PATTERN_RESEARCH':
        return refusal('CONTEXT')
    if kind == 'FIB4' and (context != 'VERIFIED_MASLD_RISK_RESEARCH' or
            acute_illness is not False or type(age_years) is not int or not 35<=age_years<=65):
        return refusal('CONTEXT')
    obs=tuple(observations)
    try:
        coverage=liver_coverage(obs,subject=subject,episode=episode)
    except ValueError:
        return refusal('SCOPE_OR_CONFLICT')
    required=('ALT','ALP') if kind=='R_FACTOR' else ('ALT','AST','PLT')
    if any(coverage[a]!='AVAILABLE' for a in required):
        return refusal('INPUT_UNAVAILABLE')
    by={o.analyte:o for o in obs if o.analyte in required}
    try:
        with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
            alt=dec(by['ALT'].value)
            if kind=='R_FACTOR':
                alt_uln=dec(by['ALT'].uln); alp_uln=dec(by['ALP'].uln)
                alp=dec(by['ALP'].value)
                if min(alt_uln,alp_uln,alp)<=0:
                    return refusal('DENOMINATOR')
                val=(alt/alt_uln)/(alp/alp_uln)
            else:
                plt=dec(by['PLT'].value); ast=dec(by['AST'].value)
                if min(alt,plt)<=0:
                    return refusal('DENOMINATOR')
                val=D(age_years)*ast/(plt*alt.sqrt())
            if not val.is_finite():
                return refusal('NUMERIC')
            value=str(val)
    except (ValueError, DecimalException):
        return refusal('NUMERIC_OR_ULN')
    return {'status':'RESEARCH_ONLY','kind':kind,'value':value,
            'algorithm':'A10-reference-0.2','observation_ids':[by[a].id for a in required],
            'clinical_conclusion':None}


class LiverReferenceTests(unittest.TestCase):
    def setUp(self):
        from dataclasses import replace
        self.replace=replace
        self.alt=LiverObservation('a','s','e','ALT','serum','U/L','80','40',True,True)
        self.alp=LiverObservation('b','s','e','ALP','serum','U/L','120','120',True,True)
        self.ast=LiverObservation('c','s','e','AST','serum','U/L','36',None,True,True)
        self.plt=LiverObservation('d','s','e','PLT','whole_blood','10^9/L','200',None,True,True)
    def r(self,obs=None,**kw):
        opts=dict(mode='RESEARCH',subject='s',episode='e',context='VERIFIED_INJURY_PATTERN_RESEARCH'); opts.update(kw)
        return research_liver_index('R_FACTOR',[self.alt,self.alp] if obs is None else obs,**opts)
    def f(self,obs=None,**kw):
        opts=dict(mode='RESEARCH',subject='s',episode='e',context='VERIFIED_MASLD_RISK_RESEARCH',age_years=50,acute_illness=False); opts.update(kw)
        return research_liver_index('FIB4',[self.replace(self.alt,value='81'),self.ast,self.plt] if obs is None else obs,**opts)
    def test_r_value(self): self.assertEqual(D(self.r()['value']),D('2'))
    def test_fib4_value(self): self.assertEqual(D(self.f()['value']),D('1'))
    def test_r_no_diagnosis(self): self.assertIsNone(self.r()['clinical_conclusion'])
    def test_r_independent(self): self.assertAlmostEqual(float(self.r()['value']),80*120/(40*120))
    def test_f_independent(self): self.assertAlmostEqual(float(self.f()['value']),50*36/(200*math.sqrt(81)))
    def test_decimal_context(self):
        with localcontext() as c:
            c.prec=4
            low=self.r([self.replace(self.alt,value='83'),self.replace(self.alp,value='97')])
        high=self.r([self.replace(self.alt,value='83'),self.replace(self.alp,value='97')])
        self.assertEqual(low,high)
    def test_missing(self): self.assertEqual(self.r([self.alt])['reason'],'INPUT_UNAVAILABLE')
    def test_empty_coverage(self): self.assertEqual(set(liver_coverage([],subject='s',episode='e').values()),{'NOT_MEASURED'})
    def test_coverage(self): self.assertEqual(liver_coverage([self.alt],subject='s',episode='e')['ALT'],'AVAILABLE')
    def test_duplicate(self): self.assertEqual(self.r([self.alt,self.alt,self.alp]),self.r())
    def test_duplicate_conflict(self): self.assertEqual(self.r([self.alt,self.replace(self.alt,value='81'),self.alp])['reason'],'SCOPE_OR_CONFLICT')
    def test_distinct_id_conflict(self): self.assertEqual(self.r([self.alt,self.replace(self.alt,id='alt2'),self.alp])['reason'],'INPUT_UNAVAILABLE')
    def test_subject(self): self.assertEqual(self.r([self.alt,self.replace(self.alp,subject='x')])['reason'],'SCOPE_OR_CONFLICT')
    def test_episode(self): self.assertEqual(self.r([self.alt,self.replace(self.alp,episode='x')])['reason'],'SCOPE_OR_CONFLICT')
    def test_matrix(self): self.assertEqual(self.r([self.alt,self.replace(self.alp,matrix='rbc')])['reason'],'INPUT_UNAVAILABLE')
    def test_units(self): self.assertEqual(self.f([self.alt,self.ast,self.replace(self.plt,unit='10^6/L')])['reason'],'INPUT_UNAVAILABLE')
    def test_quality(self): self.assertEqual(self.r([self.alt,self.replace(self.alp,quality_ok=False)])['reason'],'INPUT_UNAVAILABLE')
    def test_unverified(self): self.assertEqual(self.r([self.alt,self.replace(self.alp,verified=False)])['reason'],'INPUT_UNAVAILABLE')
    def test_censored(self): self.assertEqual(self.r([self.alt,self.replace(self.alp,comparator='<')])['reason'],'INPUT_UNAVAILABLE')
    def test_nan(self): self.assertEqual(self.r([self.alt,self.replace(self.alp,value='NaN')])['reason'],'INPUT_UNAVAILABLE')
    def test_uln_missing(self): self.assertEqual(self.r([self.alt,self.replace(self.alp,uln=None)])['reason'],'NUMERIC_OR_ULN')
    def test_uln_zero(self): self.assertEqual(self.r([self.alt,self.replace(self.alp,uln='0')])['reason'],'DENOMINATOR')
    def test_alp_zero(self): self.assertEqual(self.r([self.alt,self.replace(self.alp,value='0')])['reason'],'DENOMINATOR')
    def test_plt_zero(self): self.assertEqual(self.f([self.alt,self.ast,self.replace(self.plt,value='0')])['reason'],'DENOMINATOR')
    def test_alt_zero(self): self.assertEqual(self.f([self.replace(self.alt,value='0'),self.ast,self.plt])['reason'],'DENOMINATOR')
    def test_mode(self): self.assertEqual(self.r(mode='PERSONAL')['reason'],'MODE')
    def test_clinical(self): self.assertEqual(self.f(mode='CLINICAL')['reason'],'MODE')
    def test_context(self): self.assertEqual(self.r(context='AUTHOR_CLAIM')['reason'],'CONTEXT')
    def test_age(self): self.assertEqual(self.f(age_years=34)['reason'],'CONTEXT'); self.assertEqual(self.f(age_years=66)['reason'],'CONTEXT')
    def test_acute(self): self.assertEqual(self.f(acute_illness=True)['reason'],'CONTEXT'); self.assertEqual(self.f(acute_illness=None)['reason'],'CONTEXT')
    def test_aw_research(self): self.assertEqual(author_claim_route('AW01','RESEARCH','READ_ATTRIBUTED'),'R_ONLY')
    def test_aw_personal(self): self.assertEqual(author_claim_route('AW01','PERSONAL','READ_ATTRIBUTED'),'BLOCKED')
    def test_aw_promotion(self): self.assertEqual(author_claim_route('AW01','RESEARCH','PROMOTE_G'),'BLOCKED')
    def test_aw_treatment(self): self.assertEqual(author_claim_route('AW05','RESEARCH','PRESCRIBE'),'BLOCKED')
    def test_aw_unknown(self): self.assertEqual(author_claim_route('AW99','RESEARCH','READ_ATTRIBUTED'),'BLOCKED')


if __name__ == '__main__':
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(c) for c in (ReferenceTests,LiverReferenceTests)])
    result=unittest.TextTestRunner(verbosity=1).run(suite)
    print('Mg deviation %:',relative_low('52.99','58.07'))
    print('Mg, K mmol/L:',mg_l_to_mmol_l('52.99','24.305'),mg_l_to_mmol_l('3219.85','39.0983'))
    print('RCV %:',100*rcv(.03,.05))
    print('RMSSD ms:',rmssd([800,820,800],accepted=True))
    print('Kalman:',scalar_update(10,4,1,5,12))
    print('Economic scenario RUB:',D('3015')+D('.35')*D('5975'))
    raise SystemExit(not result.wasSuccessful())
