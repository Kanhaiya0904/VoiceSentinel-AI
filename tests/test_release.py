from src.evaluate import evaluate


def test_release_sample_and_structural_workloads():
    r=evaluate(100,2027)
    assert r['passed'] and all(x['passed'] for x in r['samples'])
    for name in ('challenge','structural','validation'):
        assert sum(r[name]['confusion'].values())==100
        assert r[name]['structural_misses']==0


def test_release_different_seed():
    r=evaluate(150,931)
    assert r['passed'] and r['validation']['config']['seed']==931
    assert r['validation']['config']['calls']==150
