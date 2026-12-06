from test_phase4 import ws, headers, add, SAFE, W
from src.core.samples import sample_events
from src.core.analysis import analyze


def test_empty_overview(ws):
    c,_=ws
    d=c.get(W+'/overview',headers=headers(c)).json()
    assert d['counts']['audits']==0 and d['daily']==[] and d['pending']==[] and not d['truncated']


def test_overview_authentication(ws):
    c,_=ws
    assert c.get(W+'/overview').status_code==401
    h=headers(c,'analyst')
    assert c.get(W+'/overview',headers=h).status_code==200
    assert c.get(W+'/overview?limit=1001',headers=h).status_code==422
    assert c.get(W+'/overview?limit=0',headers=h).status_code==422


def test_counts_and_review_immutability(ws):
    c,_=ws; h=headers(c)
    a=add(c,h)['record']['id']; add(c,h,SAFE); b=add(c,h)['record']['id']
    assert c.post(W+'/audits/'+a+'/review',headers=h,json={'disposition':'false_positive'}).status_code==200
    d=c.get(W+'/overview',headers=h).json(); n=d['counts']
    assert (n['audits'],n['flagged'],n['no_findings'],n['pending'],n['resolved'],n['no_review'])==(3,2,1,1,1,1)
    assert n['events']==10 and n['findings']==4
    assert sum(d['severity'].values())==4 and sum(d['risk'].values())==3
    assert sum(x['audits'] for x in d['daily'])==3
    assert d['pending'][0]['id']==b and d['recent'][0]['id']==b
    assert 'alice@example.test' not in str(d) and 'private-id' not in str(d)


def test_window_and_truncation(ws):
    c,_=ws;h=headers(c); add(c,h); b=add(c,h,SAFE)['record']['id']
    d=c.get(W+'/overview?limit=1',headers=h).json()
    assert d['truncated'] and d['counts']['audits']==1 and d['counts']['flagged']==0 and d['recent'][0]['id']==b


def test_snapshot_bounds_and_no_writes(ws):
    c,s=ws;h=headers(c); events=sample_events(False); result=analyze(events)
    for _ in range(14):s.record('analyst',events,result)
    before=s.verify();d=c.get(W+'/overview',headers=h).json(); after=s.verify()
    assert d['counts']['pending']==14 and len(d['recent'])==len(d['pending'])==12
    assert before==after


def test_review_only_is_not_flagged(ws):
    c,s=ws;h=headers(c);events=sample_events(True);result=analyze(events)
    result.update(review_required=True,risk_score=35,review_reasons=['SEMANTIC_UNAVAILABLE'],semantic_status='unavailable')
    s.record('analyst',events,result)
    d=c.get(W+'/overview',headers=h).json()
    assert d['counts']['flagged']==0 and d['counts']['pending']==1 and d['risk']['medium']==1
