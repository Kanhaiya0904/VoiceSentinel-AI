"""Optional best-effort notifications. No transcript, token, or customer identifiers in messages."""
import json
import os
import re
from threading import BoundedSemaphore
from urllib.request import Request, urlopen

class Telegram:
    def __init__(self,metrics):
        self.metrics=metrics
        self.token=os.getenv('VOICESENTINEL_TELEGRAM_TOKEN','')
        self.chat=os.getenv('VOICESENTINEL_TELEGRAM_CHAT_ID','')
        self.enabled=bool(re.fullmatch(r'[0-9]+:[A-Za-z0-9_-]+',self.token) and re.fullmatch(r'-?[0-9]+',self.chat))
        self.auto=self.enabled and os.getenv('VOICESENTINEL_TELEGRAM_AUTO')=='1'
        self.slots=BoundedSemaphore(2)
    def deliver(self,text):
        if not self.enabled: return 'disabled'
        if not self.slots.acquire(blocking=False):
            self.metrics.alert('dropped');return 'busy'
        try:
            req=Request('https://api.telegram.org/bot'+self.token+'/sendMessage',data=json.dumps({'chat_id':self.chat,'text':text}).encode(),headers={'Content-Type':'application/json'},method='POST')
            with urlopen(req,timeout=5) as response:
                result=json.loads(response.read(65536))
            ok=isinstance(result,dict) and result.get('ok') is True
            status='sent' if ok else 'failed'
        except Exception:
            status='failed'  # Never surface exception URLs, which include credentials.
        finally:
            self.slots.release()
        self.metrics.alert(status)
        return status
    def notify(self,record,outcome):
        count=sum(f['severity']=='CRITICAL' for f in outcome['findings'])
        if self.auto and count:
            return self.deliver(f"VoiceSentinel AI | Critical audit\nAudit: {record['id']}\nRisk: {outcome['risk_score']}/100\nCritical findings: {count}\nReview in the protected workspace.")
        return 'skipped'
