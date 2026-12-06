import pytest
from fastapi.testclient import TestClient
from src.lab.generator import generate, FAMILIES
from src.lab.benchmark import run, percentile
from src.main import create_app


def test_generator_reproducible():
    assert generate(31,2027)==generate(31,2027)
    assert generate(31,2027)!=generate(31,2028)


def test_generator_coverage_and_independent_labels():
    cases=[generate(i,999) for i in range(500)]
    assert {c.family for c in cases}==set(FAMILIES)
    assert all(bool(c.expected)==(c.family!='safe') for c in cases)


@pytest.mark.parametrize('seed',[0,42,2027])
def test_structural_invariants(seed):
    r=run(500,seed,'structural')
    assert r['structural_cases']>0 and r['structural_misses']==0
    assert r['confusion']['fp']==r['confusion']['fn']==0


def test_metric_accounting():
    r=run(1000,2027)
    c=r['confusion']
    assert sum(c.values())==1000
    assert r['precision']==c['tp']/(c['tp']+c['fp'])
    assert r['recall']==c['tp']/(c['tp']+c['fn'])
    assert r['f1']==2*c['tp']/(2*c['tp']+c['fp']+c['fn'])
    assert r['latency_ms']['p50']<=r['latency_ms']['p95']<=r['latency_ms']['p99']
    assert sum(f['calls'] for f in r['families'].values())==1000
    assert len(r['mismatches']) <= 20


def test_worker_reproducibility():
    a=run(300,23,workers=1); b=run(300,23,workers=2)
    for key in ('confusion','families','mismatches','structural_misses','events_submitted'):
        assert a[key]==b[key]


def test_undefined_metric():
    assert run(50,1,'adversarial')['false_positive_rate'] is None


def test_nearest_rank():
    assert percentile([1000000,2000000,3000000,4000000],.5)==2


@pytest.mark.parametrize('calls',[0,1000001])
def test_invalid_cli_bounds(calls):
    with pytest.raises(ValueError): run(calls)


def test_lab_api(monkeypatch):
    monkeypatch.setenv('VOICESENTINEL_WORKSPACE','0')
    c=TestClient(create_app()); r=c.post('/api/v1/lab/run',json={'calls':100,'seed':2})
    assert r.status_code==200 and sum(r.json()['confusion'].values())==100
    assert c.post('/api/v1/lab/run',json={'calls':5001}).status_code==422
    assert c.post('/api/v1/lab/run',json={'calls':'100'}).status_code==422


def test_lab_protected(monkeypatch,tmp_path):
    monkeypatch.setenv('VOICESENTINEL_WORKSPACE','1')
    monkeypatch.setenv('VOICESENTINEL_JWT_SECRET','x'*64)
    monkeypatch.setenv('VOICESENTINEL_ADMIN_PASSWORD','admin-example-123')
    monkeypatch.setenv('VOICESENTINEL_ANALYST_PASSWORD','analyst-example-456')
    monkeypatch.setenv('VOICESENTINEL_DATABASE',str(tmp_path/'test.sqlite3'))
    c=TestClient(create_app())
    assert c.post('/api/v1/lab/run',json={'calls':10}).status_code==401
    login=c.post('/api/v1/workspace/login',json={'username':'analyst','password':'analyst-example-456'})
    assert login.status_code==200
    headers={'Authorization':'Bearer '+login.json()['access_token']}
    assert c.post('/api/v1/lab/run',json={'calls':10},headers=headers).status_code==200
    assert c.get('/api/v1/workspace/audits',headers=headers).json()['records']==[]
