"""Offline sample evaluation using the same deterministic analysis as the API."""
import argparse
import json
from time import perf_counter
from src.core.analysis import analyze
from src.core.samples import sample_events
from src.lab.benchmark import run


def evaluate(calls=1000, seed=2027):
    start=perf_counter()
    samples=[]
    for safe in (True, False):
        result=analyze(sample_events(safe),False)
        codes=sorted({f['code'] for f in result['findings']})
        expected=[] if safe else ['UNAUTHORIZED_ACTION']
        samples.append({'scenario':'authorized' if safe else 'unauthorized','status':result['status'],
                        'expected_codes':expected,'observed_codes':codes,
                        'passed':codes==expected and result['status']==('PASS' if safe else 'FLAGGED')})
    challenge=run(calls,seed,'mixed','challenge',1)
    structural=run(calls,seed,'structural','challenge',1)
    validation=run(calls,seed,'mixed','validation',1)
    passed=all(s['passed'] for s in samples) and all(r['structural_misses']==0 for r in (challenge,structural,validation))
    return {'schema':1,'scope':'offline synthetic evaluation; no external services','passed':passed,
            'elapsed_seconds':perf_counter()-start,'samples':samples,'challenge':challenge,'structural':structural,
            'validation':validation,'pass_criterion':'sample verdicts/codes and zero tested structural misses; language misses remain reported'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--calls',type=int,default=1000,help='Calls per workload (1–100000)')
    parser.add_argument('--seed',type=int,default=2027)
    args=parser.parse_args()
    if not 1<=args.calls<=100000 or not 0<=args.seed<=2**32-1:
        parser.error('calls or seed out of range')
    report=evaluate(args.calls,args.seed)
    print(json.dumps(report,indent=2))
    return int(not report['passed'])

if __name__=='__main__':
    raise SystemExit(main())
