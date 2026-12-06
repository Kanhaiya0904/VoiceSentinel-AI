import csv, io, json
import pytest
from starlette.websockets import WebSocketDisconnect
from test_phase4 import ws,headers,add,UNSAFE,P,W
from src.monitoring.metrics import Metrics
from src.monitoring.alerts import Telegram
from src.monitoring import alerts

M=P+'/monitoring'

def test_monitoring_permissions(ws):
    c,_=ws;h=headers(c,'analyst')
    assert c.get(M+'/status').status_code==401
    assert c.get(M+'/reports/csv').status_code==401
    assert c.get(M+'/metrics',headers=h).status_code==403
    assert c.post(M+'/telegram/test',headers=h).status_code==403
    assert c.get(M+'/status',headers=h).status_code==200

def test_csv_metadata_and_limits(ws):
    c,_=ws;h=headers(c,'analyst');add(c,h);add(c,h)
    r=c.get(M+'/reports/csv?limit=1',headers=h)
    assert r.status_code==200 and r.headers['X-Report-Truncated']=='true'
    rows=list(csv.DictReader(io.StringIO(r.text)))
    assert len(rows)==1 and rows[0]['status']=='FLAGGED'
    assert all(s not in r.text for s in ['123456','alice@example.test','private-id-888888'])
    assert c.get(M+'/reports/csv?limit=1001',headers=h).status_code==422
    assert c.get(M+'/reports/zip',headers=h).status_code==404

def test_pdf(ws):
    pytest.importorskip('reportlab')
    c,_=ws;h=headers(c);add(c,h)
    r=c.get(M+'/reports/pdf',headers=h)
    assert r.status_code==200 and r.content.startswith(b'%PDF-')
    assert r.headers['content-type']=='application/pdf'

def test_metrics(ws):
    c,_=ws;h=headers(c);add(c,h)
    r=c.get(M+'/metrics',headers=h)
    assert r.status_code==200 and 'voicesentinel_audits_total{result="FLAGGED"} 1' in r.text
    assert 'voicesentinel_http_duration_seconds_bucket{le="+Inf"}' in r.text
    assert 'alice@example.test' not in r.text

def test_telegram_disabled(ws,monkeypatch):
    c,_=ws;c.app.state.telegram.enabled=False
    assert c.post(M+'/telegram/test',headers=headers(c)).json()=={'status':'disabled'}

def test_telegram_safe_payload(monkeypatch):
    monkeypatch.setenv('VOICESENTINEL_TELEGRAM_TOKEN','123:TEST_fake')
    monkeypatch.setenv('VOICESENTINEL_TELEGRAM_CHAT_ID','123')
    monkeypatch.setenv('VOICESENTINEL_TELEGRAM_AUTO','1')
    messages=[]
    class R:
        def __enter__(self):return self
        def __exit__(self,*_):pass
        def read(self,n):return b'{"ok":true}'
    def fake(req,timeout):
        assert timeout==5
        messages.append(json.loads(req.data)['text']);return R()
    monkeypatch.setattr(alerts,'urlopen',fake)
    m=Metrics();a=Telegram(m)
    record={'id':'AUD-TEST'};outcome={'risk_score':90,'findings':[{'severity':'CRITICAL','reason':'private secret'}],'raw':'alice@example.test'}
    assert a.notify(record,outcome)=='sent'
    assert 'AUD-TEST' in messages[0] and 'private secret' not in messages[0] and 'alice@example.test' not in messages[0]
    assert a.notify(record,{'risk_score':0,'findings':[]})=='skipped'
    assert 'voicesentinel_telegram_alerts_total{result="sent"} 1' in m.render()

def test_telegram_failure(monkeypatch):
    monkeypatch.setenv('VOICESENTINEL_TELEGRAM_TOKEN','123:TEST_fake');monkeypatch.setenv('VOICESENTINEL_TELEGRAM_CHAT_ID','123')
    def fail(*a,**k):raise TimeoutError('private token')
    monkeypatch.setattr(alerts,'urlopen',fail)
    assert Telegram(Metrics()).deliver('test')=='failed'

def test_stream_auth_and_snapshot(ws):
    c,_=ws;h=headers(c);token=h['Authorization'].split()[1]
    with c.websocket_connect(M+'/stream') as s:
        s.send_text(token);r=s.receive_json();assert r['type']=='snapshot' and r['data']['counts']['audits']==0
        add(c,h)
        r=s.receive_json();assert r['data']['counts']['audits']==1 and r['data']['counts']['flagged']==1
        assert 'alice@example.test' not in str(r)

def test_stream_invalid_token(ws):
    c,_=ws
    with c.websocket_connect(M+'/stream') as s:
        s.send_text('bad')
        with pytest.raises(WebSocketDisconnect) as exc:s.receive_json()
        assert exc.value.code==1008

def test_stream_cross_origin(ws):
    c,_=ws
    with pytest.raises(WebSocketDisconnect):
        with c.websocket_connect(M+'/stream',headers={'origin':'https://other.test'}):pass
