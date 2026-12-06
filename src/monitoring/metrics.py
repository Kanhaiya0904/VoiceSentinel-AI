"""Bounded-cardinality process-local Prometheus text exposition."""
from threading import Lock

BUCKETS = (.005,.01,.025,.05,.1,.25,.5,1,2.5,5,10)

class Metrics:
    def __init__(self):
        self.lock = Lock()
        self.requests = dict.fromkeys(('2xx','3xx','4xx','5xx','other'),0)
        self.buckets = [0]*len(BUCKETS)
        self.count = 0
        self.total = 0.0
        self.audits = {'PASS':0,'FLAGGED':0}
        self.alerts = {'sent':0,'failed':0,'dropped':0}
    def request(self,status,seconds):
        group = f'{status//100}xx'
        with self.lock:
            self.requests[group if group in self.requests else 'other'] += 1
            self.count += 1; self.total += seconds
            for i,b in enumerate(BUCKETS): self.buckets[i] += int(seconds <= b)
    def audit(self,status):
        with self.lock: self.audits[status] += 1
    def alert(self,status):
        with self.lock: self.alerts[status] += 1
    def render(self):
        with self.lock:
            lines=['# HELP voicesentinel_http_requests_total Completed HTTP requests excluding metrics scrapes.', '# TYPE voicesentinel_http_requests_total counter']
            lines += [f'voicesentinel_http_requests_total{{status="{k}"}} {v}' for k,v in self.requests.items()]
            lines += ['# HELP voicesentinel_http_duration_seconds HTTP response construction latency.', '# TYPE voicesentinel_http_duration_seconds histogram']
            lines += [f'voicesentinel_http_duration_seconds_bucket{{le="{b:g}"}} {v}' for b,v in zip(BUCKETS,self.buckets)]
            lines += [f'voicesentinel_http_duration_seconds_bucket{{le="+Inf"}} {self.count}',f'voicesentinel_http_duration_seconds_count {self.count}',f'voicesentinel_http_duration_seconds_sum {self.total:.9f}']
            for name,values in [('audits',self.audits),('telegram_alerts',self.alerts)]:
                lines += [f'# TYPE voicesentinel_{name}_total counter']
                lines += [f'voicesentinel_{name}_total{{result="{k}"}} {v}' for k,v in values.items()]
            return '\n'.join(lines)+'\n'
