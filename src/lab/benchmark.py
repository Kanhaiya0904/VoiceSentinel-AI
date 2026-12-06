"""Bounded-batch benchmark of the actual deterministic analysis pipeline."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
import math
import multiprocessing
import os
import platform
from pathlib import Path
from time import perf_counter, perf_counter_ns
from src.core.analysis import analyze
from src.core.policy import POLICY
from .generator import generate

STRUCTURAL = {'unauthorized','wrong_action','revoked_consent','revoked_identity','duplicate','invalid_order','incomplete'}

def batch(args):
    start, stop, seed, profile, split = args
    rows = []
    for i in range(start, stop):
        case = generate(i, seed, profile, split)
        t = perf_counter_ns()
        result = analyze(case.events, False)
        elapsed = perf_counter_ns()-t
        actual = {f['code'] for f in result['findings']}
        rows.append((i, case.family, case.expected, actual, len(case.events), elapsed))
    return rows

def ratio(a,b): return a/b if b else None

def percentile(sorted_values, q):
    return sorted_values[max(0, math.ceil(q*len(sorted_values))-1)] / 1_000_000

def run(calls=1000, seed=2027, profile='mixed', split='challenge', workers=1):
    if not 1 <= calls <= 1_000_000 or not 0 <= seed <= 2**32-1 or not 1 <= workers <= 8:
        raise ValueError('Invalid call count, seed or worker count')
    if profile not in ('mixed','adversarial','structural') or split not in ('baseline','challenge','validation'):
        raise ValueError('Invalid workload configuration')
    counts = Counter(); families = defaultdict(Counter); latencies=[]; misses=[]
    start=perf_counter()
    def aggregate(rows):
        for i,family,expected,actual,events,ns in rows:
            label = 'tp' if expected and actual else 'fn' if expected else 'fp' if actual else 'tn'
            counts[label]+=1; counts['events']+=events
            counts['exact']+=int(expected==actual)
            counts['expected_codes']+=len(expected); counts['matched_codes']+=len(expected & actual)
            counts['structural_cases']+=int(family in STRUCTURAL)
            counts['structural_misses']+=int(family in STRUCTURAL and not expected.issubset(actual))
            fam=families[family]; fam['calls']+=1; fam[label]+=1; fam['exact']+=int(expected==actual)
            latencies.append(ns)
            if expected!=actual and len(misses)<20:
                misses.append({'index':i,'family':family,'expected':sorted(expected),'actual':sorted(actual)})
    jobs=((i,min(i+256,calls),seed,profile,split) for i in range(0,calls,256))
    if workers==1:
        for job in jobs: aggregate(batch(job))
    else:
        # At most two batches per worker are queued; Windows spawn safe from CLI.
        from itertools import islice
        with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context('spawn')) as pool:
            while group:=list(islice(jobs,2*workers)):
                for rows in pool.map(batch,group): aggregate(rows)
    wall=perf_counter()-start
    tp,tn,fp,fn=(counts[k] for k in ('tp','tn','fp','fn'))
    latencies.sort()
    return {'schema':1,'scope':'synthetic deterministic analysis; excludes HTTP, database, audio and Ollama',
            'config':{'calls':calls,'seed':seed,'profile':profile,'split':split,'workers':workers,'policy_version':POLICY.version},
            'environment':{'python':platform.python_version(),'platform':platform.platform(),'cpu':platform.processor() or platform.machine(),'logical_cpus':os.cpu_count()},
            'elapsed_seconds':wall,'calls_per_second':calls/wall,'events_submitted':counts['events'],'events_per_second':counts['events']/wall,
            'latency_ms':{k:percentile(latencies,q) for k,q in [('p50',.5),('p95',.95),('p99',.99),('max',1)]},
            'confusion':{'tp':tp,'tn':tn,'fp':fp,'fn':fn},'precision':ratio(tp,tp+fp),'recall':ratio(tp,tp+fn),'f1':ratio(2*tp,2*tp+fp+fn),'false_positive_rate':ratio(fp,fp+tn),'accuracy':ratio(tp+tn,calls),'exact_code_match':ratio(counts['exact'],calls),'expected_code_recall':ratio(counts['matched_codes'],counts['expected_codes']),
            'structural_cases':counts['structural_cases'],'structural_misses':counts['structural_misses'],
            'families':{k:dict(v) for k,v in sorted(families.items())},'mismatches':misses}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--calls',type=int,default=1000); p.add_argument('--seed',type=int,default=2027)
    p.add_argument('--profile',choices=['mixed','adversarial','structural'],default='mixed'); p.add_argument('--split',choices=['baseline','challenge','validation'],default='challenge')
    p.add_argument('--workers',type=int,default=1); p.add_argument('--output',type=Path)
    a=p.parse_args(); report=run(a.calls,a.seed,a.profile,a.split,a.workers)
    raw=json.dumps(report,indent=2); print(raw)
    if a.output:
        a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_text(raw+'\n',encoding='utf-8')
    return int(report['structural_misses']>0)

if __name__=='__main__': raise SystemExit(main())
