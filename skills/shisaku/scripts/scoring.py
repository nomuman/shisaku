"""Pure scoring functions. Verification records are attestations by independent agents."""
import math
import statistics
from fractions import Fraction
from catalog import CORE, NAMES, roster, rows, sources, require

WEIGHTS = [20,15,15,15,15,10,10]
AXES = {
    'en':['Core value','Coherence','Usability','Well-being','Agency & ethics','Originality','Sustainability'],
    'ja':['本質的価値','一貫性','使いやすさ','幸福','自律性・倫理','独創性','持続可能性'],
}
MODES = {'quick':(3,0),'standard':(5,1),'deep':(14,2),'custom':(None,0)}
OPS = ('review','invent','improve','compare')


def text(value):
    return isinstance(value,str) and bool(value.strip())


def points(scores, weights=WEIGHTS):
    require(type(scores) is list and len(scores)==len(weights), 'Wrong number of scores')
    total, available = 0, 0
    for x, weight in zip(scores,weights):
        if x is not None:
            require(type(x) in (int,float) and math.isfinite(x) and 0<=x<=weight,
                    f'Score {x} outside [0,{weight}]')
            total += x
            available += weight
    return (100*total/available if available else None), available


def rate(value):
    return round(value,4) if value is not None else None


def check_panel(mode, panel):
    require(mode in MODES, 'Unknown mode')
    require(type(panel) is list and panel and all(p in roster() for p in panel)
            and len(set(panel))==len(panel),'Unknown, empty or repeated selection')
    require(mode!='deep' or set(panel)==set(CORE),'Deep requires core reviewers')
    size = MODES[mode][0]
    require(size is None or len(panel)==size,f'{mode} requires {size} reviewers')


def draft(panel, mode='custom', lang='ja', operation='review'):
    check_panel(mode,panel)
    return dict(version=1, title='', subject='', lang=lang, mode=mode, operation=operation,
                panel=panel, execution='simulation', rounds=0, summary='', agreements=[],
                minority=[], tensions=[], actions=[], critical=[], impact=['']*4,
                reviews=[dict(id=p,worker='',scores=[None]*7,initial=None,change='',
                         personal_scores=[None]*len(rows(p,'rubric')), finding='', reason='',
                         evidence='', source_id='', checked=False,verifier='',verification='')
                         for p in panel])


def coverage_gaps(data, masks):
    """Flag thin evidence without assigning values to unobserved criteria."""
    majority = data["pool"] // 2 + 1
    if len(masks) < majority:
        return None
    gaps = []
    for axis, observed in zip(data["axes"], zip(*masks)):
        count = sum(observed)
        if count < majority:
            gaps.append(dict(axis=axis, assessed=count, needed=majority - count))
    return sorted(gaps, key=lambda gap: gap["assessed"])


def aggregate(raw):
    lang, mode, panel = raw['lang'],raw['mode'],raw['panel']
    check_panel(mode,panel)
    require(lang in AXES and raw['operation'] in OPS and raw['version']==1,'Invalid language, operation or schema')
    require(raw['execution'] in ('parallel','batched','sequential','simulation'),'Missing execution provenance')
    for k in ('title','subject','summary'):
        require(text(raw[k]),f'Missing {k}')
    for k in ('agreements','minority','tensions','actions','critical','impact'):
        require(type(raw[k]) is list and all(text(x) for x in raw[k]), f'Invalid {k}')
    require(len(raw['impact'])==4, 'Four impact notes required')
    require(type(raw['rounds']) is int and 0<=raw['rounds']<=
            (MODES[mode][1] if mode!='custom' else 10), 'Invalid round count')
    def role(b,field):
        value=b.get(field,'')
        require(isinstance(value,str) and len(value)<=100,'Invalid role alias')
        return value.strip().casefold()
    workers = [role(b,'worker') for b in raw['reviews'] if role(b,'worker')]
    sim = raw['execution']=='simulation'
    require(sim or len(workers)==len(set(workers)), 'Reviews need separate workers')
    result = {k:raw[k] for k in ('version','title','subject','summary','lang','mode','operation','panel',
              'execution','rounds','agreements','minority','tensions','actions','critical','impact')}
    seen, counted, before, reports = set(), [], [], []
    for ballot in raw['reviews']:
        who = ballot['id']
        require(who in panel and who not in seen, 'Unselected or duplicate ballot')
        seen.add(who)
        for k in ('finding','reason','evidence','verification'):
            require(text(ballot[k]),f'{who}: need {k}')
        src = sources(who)
        require(ballot['source_id'] in src,f'{who}: unknown source')
        source = src[ballot['source_id']]
        checked = ballot['checked']
        require(type(checked) is bool,'Use a boolean for checked')
        if not sim:
            require(text(ballot['worker']), 'Missing worker identity')
            if checked:
                require(text(ballot['verifier']) and role(ballot,'verifier') not in workers,
                        'Verification must be independent of all authors')
        score, cov = points(ballot['scores'])
        original = ballot.get('initial')
        if original is not None:
            prior, _ = points(original)
            require([x is None for x in original]==[x is None for x in ballot['scores']],
                    'Do not change assessed axes between rounds')
            if original!=ballot['scores']:
                require(raw['rounds']>0 and text(ballot.get('change')), 'Explain revised scores')
        else:
            require(not raw['rounds'], 'Include first scores after debate')
            prior = score
        personal_rubric=rows(who,'rubric')
        personal, personal_cov = points(ballot['personal_scores'],[x['max'] for x in personal_rubric])
        if source['kind']=='C':
            checked=False
        if (not checked and not sim) or score is None:
            status='held'
            score=prior=personal=None
        elif sim or cov<70:
            status='reference'
        else:
            status='valid'
            counted.append(score)
            before.append(prior)
        require(isinstance(ballot.get('change',''),str), 'Change must be plain text')
        public={k:ballot[k] for k in ('id','finding','reason','evidence','scores','personal_scores',
                                     'source_id','checked','verification')}
        public['initial']=original
        public['checked']=checked
        public['personal_rubric']=personal_rubric
        reports.append(dict(public, name=NAMES.get(who,(who,who))[lang=='ja'], source=source,
                       score=rate(score), initial_score=rate(prior), personal=rate(personal),
                       personal_coverage=personal_cov, coverage=cov, status=status,
                       change=ballot.get('change','')))
    require(reports, 'At least one review required')
    n=len(panel)
    ok=len(counted)*2>n
    def center(a):
        return rate(statistics.median(a)) if ok else None
    result.update(reviews=reports, pool=n, valid=len(counted), weights=WEIGHTS, axes=AXES[lang],
                  score=center(counted),initial_score=center(before),missing=[x for x in panel if x not in seen],
                  spread=rate(max(counted)-min(counted)) if counted else None,
                  target_met=bool(ok and statistics.median(counted)>=90 and not raw['critical']),
                  comparison=[])
    masks = [[score is not None for score in r["scores"]] for r in reports if r["status"] == "valid"]
    result["coverage_gaps"] = coverage_gaps(result, masks)
    return result


def compare(a,b):
    """Calculate paired scores on common axes only. Keep original quorum."""
    require(set(a['panel'])==set(b['panel']), 'Re-run with identical panel')
    byid={r['id']:r for r in b['reviews'] if r['status']=='valid'}
    pairs=[]
    masks=[]
    for left in a['reviews']:
        if left['status']!='valid' or left['id'] not in byid:
            continue
        right=byid[left['id']]
        require(left['personal_rubric']==right['personal_rubric'] and a['weights']==b['weights'],
                'Rubric versions differ')
        both = [x is not None and y is not None for x,y in zip(left['scores'], right['scores'])]
        def matched(r):
            return points([x if ok else None for x,ok in zip(r['scores'],both)])
        old,coverage=matched(left)
        new,_=matched(right)
        if coverage>=70:
            masks.append(both)
            pairs.append(dict(id=left['id'], before=old, after=new, coverage=coverage))
    ok=len(pairs)*2>a['pool']
    b['pairs']=pairs
    b['paired_gaps'] = coverage_gaps(b, masks)
    b['comparison']=[dict(title=x['title'],score=rate(statistics.median(p[key] for p in pairs)) if ok else None,
                         notes=f"{len(pairs)} / {a['pool']} · "+x['summary'])
                     for x,key in [(a,'before'),(b,'after')]]
    b['target_met']=bool(b['target_met'] and ok and statistics.median(x['after'] for x in pairs)>=90)
    return b


def stress(raw):
    """Test the stability of a single panel without changing the official report."""
    data = aggregate(raw)
    summary = {k: data[k] for k in ("execution", "pool", "valid", "score", "target_met")}
    summary.update(coverage_gaps=data["coverage_gaps"], critical_count=len(data["critical"]), without=[], widest=[])
    if data["score"] is None:
        return summary

    eligible = [r for r in data["reviews"] if r["status"] == "valid"]
    for reviewer in eligible:
        # Keep the original panel size, blockers and unrounded scores.
        reduced = [b for b in raw["reviews"] if b["id"] != reviewer["id"]]
        if len(eligible) > 1:
            trial = aggregate({**raw, "reviews": reduced})
            score, met = trial["score"], trial["target_met"]
        else:
            score, met = None, False
        summary["without"].append(dict(id=reviewer["id"], score=score, target_met=met))

    widest = 0
    for i, (axis, maximum) in enumerate(zip(data["axes"], data["weights"])):
        marks = {r["id"]: r["scores"][i] for r in eligible if r["scores"][i] is not None}
        if len(marks) < 2:
            continue
        lo, hi = min(marks.values()), max(marks.values())
        gap = (Fraction(str(hi)) - Fraction(str(lo))) / maximum
        if gap <= 0 or gap < widest:
            continue
        if gap > widest:
            summary["widest"].clear()
            widest = gap
        summary["widest"].append(dict(axis=axis, maximum=maximum, low=lo, high=hi,
            low_ids=[who for who in marks if marks[who] == lo],
            high_ids=[who for who in marks if marks[who] == hi]))
    return summary
