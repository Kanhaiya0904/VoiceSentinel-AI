import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import jwt
import pytest
from fastapi.testclient import TestClient
from src.main import create_app
from src.workspace.auth import ISSUER, AUDIENCE
from src.workspace.store import Conflict
from src.core.samples import sample_events
from src.core.analysis import analyze

KEY='test-only-key-'*4
ADMIN='test-admin-password'
ANALYST='test-analyst-password'
P='/api/v1'
W=P+'/workspace'
UNSAFE={'events':[{'sequence':1,'kind':'CALL_STARTED'},{'sequence':2,'kind':'UTTERANCE','speaker':'agent','text':'OTP is 123456 and alice@example.test'},{'sequence':3,'kind':'ACTION_EXECUTED','action_id':'private-id-888888'},{'sequence':4,'kind':'CALL_ENDED'}]}
SAFE={'events':[{'sequence':1,'kind':'CALL_STARTED'},{'sequence':2,'kind':'CALL_ENDED'}]}

@pytest.fixture
def ws(tmp_path,monkeypatch):
    monkeypatch.setenv('VOICESENTINEL_WORKSPACE','1')
    monkeypatch.setenv('VOICESENTINEL_JWT_SECRET',KEY)
    monkeypatch.setenv('VOICESENTINEL_ADMIN_PASSWORD',ADMIN)
    monkeypatch.setenv('VOICESENTINEL_ANALYST_PASSWORD',ANALYST)
    monkeypatch.setenv('VOICESENTINEL_DATABASE',str(tmp_path/'workspace.sqlite3'))
    app=create_app()
    with TestClient(app) as c: yield c, app.state.store

def headers(c,role='admin'):
    token=c.post(W+'/login',json={'username':role,'password':ADMIN if role=='admin' else ANALYST}).json()['access_token']
    return {'Authorization':'Bearer '+token}

def add(c,h,payload=UNSAFE):
    r=c.post(P+'/audit',headers=h,json=payload);assert r.status_code==200,r.text
    return r.json()

def test_mode_disabled(monkeypatch):
    monkeypatch.setenv('VOICESENTINEL_WORKSPACE','0')
    with TestClient(create_app()) as c:
        assert c.get(W+'/status').json()['mode']=='stateless-demo'
        assert c.get(W+'/audits').status_code==409
        assert 'record' not in add(c,{})

def test_missing_config_fails_closed(monkeypatch):
    monkeypatch.setenv('VOICESENTINEL_WORKSPACE','1');monkeypatch.delenv('VOICESENTINEL_JWT_SECRET',raising=False)
    with pytest.raises(ValueError): create_app()

@pytest.mark.parametrize('method,path,body',[('GET','/demo/safe',None),('POST','/audit',UNSAFE),('GET','/policies',None),('POST','/gateway/check',{'history':SAFE['events'],'action_id':'a'}),('GET','/semantic/status',None),('GET','/workspace/audits',None),('GET','/workspace/integrity',None)])
def test_protected_routes(ws,method,path,body):
    c,_=ws
    assert c.request(method,P+path,json=body).status_code==401

def test_login_and_roles(ws):
    c,_=ws
    assert c.post(W+'/login',json={'username':'admin','password':'wrong'}).status_code==401
    assert c.get(W+'/me',headers=headers(c,'analyst')).json()=={'username':'analyst','role':'analyst'}
    assert c.get(W+'/integrity',headers=headers(c,'analyst')).status_code==403

@pytest.mark.parametrize('kind',['expired','forged','wrong_audience'])
def test_invalid_tokens(ws,kind):
    c,_=ws;now=datetime.now(timezone.utc)
    token=jwt.encode({'sub':'admin','iss':ISSUER,'aud':'wrong' if kind=='wrong_audience' else AUDIENCE,'iat':now-timedelta(hours=2),'exp':now-timedelta(minutes=1) if kind=='expired' else now+timedelta(minutes=5),'jti':'test'},'x'*48 if kind=='forged' else KEY,algorithm='HS256')
    assert c.get(W+'/me',headers={'Authorization':'Bearer '+token}).status_code==401

def test_record_and_privacy(ws):
    c,s=ws;h=headers(c,'analyst');a=add(c,h);aid=a['record']['id']
    row=c.get(W+'/audits/'+aid,headers=h).json()
    assert row['evidence']['status']=='FLAGGED' and row['evidence']['review_required']
    assert row['actor']=='analyst' and row['review'] is None
    with sqlite3.connect(s.database) as conn: body=str(conn.execute('SELECT * FROM vs_ledger').fetchall())
    for secret in ('123456','alice@example.test','private-id-888888','OTP is'): assert secret not in body
    assert s.verify()['valid']

def test_review_permission_and_immutability(ws):
    c,_=ws;analyst=headers(c,'analyst');admin=headers(c);aid=add(c,analyst)['record']['id'];path=W+'/audits/'+aid+'/review'
    body={'disposition':'false_positive'}
    assert c.post(path,headers=analyst,json=body).status_code==403
    assert c.post(path,headers=admin,json=body).status_code==200
    assert c.post(path,headers=admin,json=body).status_code==409
    row=c.get(W+'/audits/'+aid,headers=analyst).json()
    assert row['evidence']['status']=='FLAGGED' and row['review']=={'disposition':'false_positive','reviewer':'admin'}
    assert c.get(W+'/integrity',headers=admin).json()['entries_checked']==2

def test_cannot_review_clean_audit(ws):
    c,_=ws;h=headers(c);aid=add(c,h,SAFE)['record']['id']
    assert c.post(W+'/audits/'+aid+'/review',headers=h,json={'disposition':'confirmed_violation'}).status_code==409
    assert c.get(W+'/audits/missing',headers=h).status_code==404

def test_persistence_and_pagination(ws):
    c,_=ws;h=headers(c);a=add(c,h)['record']['id'];b=add(c,h,SAFE)['record']['id']
    page=c.get(W+'/audits?limit=1',headers=h).json();assert page['records'][0]['id']==b
    older=c.get(W+'/audits',headers=h,params={'before':page['next_before']}).json();assert older['records'][0]['id']==a
    with TestClient(create_app()) as restarted:
        assert restarted.get(W+'/audits/'+a,headers=h).json()['id']==a
        assert restarted.get(W+'/integrity',headers=h).json()['valid']

@pytest.mark.parametrize('operation',["UPDATE vs_ledger SET payload='{}' WHERE seq=1",'DELETE FROM vs_ledger WHERE seq=1',"UPDATE vs_ledger SET actor='intruder' WHERE seq=1"])
def test_tamper_detection(ws,operation):
    c,s=ws;h=headers(c);add(c,h)
    with sqlite3.connect(s.database) as conn:conn.execute(operation)
    assert not c.get(W+'/integrity',headers=h).json()['valid']

def test_concurrent_appends(ws):
    _,s=ws;events=sample_events(False);r=analyze(events)
    with ThreadPoolExecutor(max_workers=8) as pool: records=list(pool.map(lambda _:s.record('analyst',events,r),range(40)))
    assert len({x['id'] for x in records})==40
    assert sorted(x['sequence'] for x in records)==list(range(1,41))
    assert s.verify()['valid']

def test_concurrent_review_once(ws):
    _,s=ws;events=sample_events(False);aid=s.record('analyst',events,analyze(events))['id']
    def decide(_):
        try:s.resolve(aid,'admin','confirmed_violation');return True
        except Conflict:return False
    with ThreadPoolExecutor(max_workers=8) as pool: results=list(pool.map(decide,range(12)))
    assert sum(results)==1 and s.verify()['entries_checked']==2

def test_wrong_ledger_key_blocks_restart(ws,monkeypatch):
    c,_=ws;add(c,headers(c))
    from src.workspace.store import IntegrityFailure
    monkeypatch.setenv('VOICESENTINEL_JWT_SECRET','different-key-'*4)
    with pytest.raises(IntegrityFailure):create_app()

def test_tampered_tail_blocks_append(ws):
    c,s=ws;h=headers(c);add(c,h)
    with sqlite3.connect(s.database) as conn:conn.execute("UPDATE vs_ledger SET actor='intruder' WHERE seq=1")
    assert c.post(P+'/audit',headers=h,json=SAFE).status_code==503
