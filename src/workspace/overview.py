"""Bounded analytics over a single snapshot of persisted audit records."""
from collections import Counter
from datetime import datetime, timezone


def summarize(records: list[dict], limit: int) -> dict:
    """Records are newest-first; the extra row indicates a truncated window."""
    truncated = len(records) > limit
    records = records[:limit]
    counts = dict(audits=len(records), flagged=0, no_findings=0, pending=0,
                  resolved=0, no_review=0, events=0, findings=0)
    severity = dict(CRITICAL=0, HIGH=0, MEDIUM=0)
    codes: Counter[str] = Counter()
    risk = dict(low=0, medium=0, high=0, critical=0)
    days: dict[str, dict] = {}
    recent, pending = [], []
    for row in records:
        evidence = row['evidence']
        flagged = evidence['status'] == 'FLAGGED'
        state = 'resolved' if row['review'] is not None else 'pending' if evidence['review_required'] else 'no_review'
        counts['flagged' if flagged else 'no_findings'] += 1
        counts[state] += 1
        counts['events'] += evidence['events_submitted']
        counts['findings'] += len(evidence['findings'])
        score = evidence['risk_score']
        risk['critical' if score >= 90 else 'high' if score >= 65 else 'medium' if score >= 35 else 'low'] += 1
        for f in evidence['findings']:
            severity[f['severity']] = severity.get(f['severity'], 0) + 1
            codes[f['code']] += 1
        day = row['created_at'][:10]  # ledger timestamps are UTC
        bucket = days.setdefault(day, {'date': day, 'audits': 0, 'flagged': 0})
        bucket['audits'] += 1
        bucket['flagged'] += int(flagged)
        entry = {k:row[k] for k in ('id','actor','created_at')}
        entry.update(status=evidence['status'], risk_score=score, review_state=state, findings=len(evidence['findings']))
        if len(recent) < 12: recent.append(entry)
        if state == 'pending' and len(pending) < 12: pending.append(entry)
    return {'scope':'latest_persisted_audits', 'limit':limit, 'truncated':truncated,
            'generated_at':datetime.now(timezone.utc).isoformat(), 'counts':counts,
            'severity':severity, 'risk':risk, 'top_codes':[{'code':code,'count':n} for code,n in sorted(codes.items(),key=lambda pair:(-pair[1],pair[0]))[:10]],
            'daily':sorted(days.values(),key=lambda d:d['date'])[-14:], 'recent':recent, 'pending':pending}
