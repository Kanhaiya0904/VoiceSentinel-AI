"""Presentation and triage layer; deterministic findings remain authoritative."""
from .audit import Event, audit
from .explain import explain
from .language import scripts
from .privacy import redact
from .semantic import assess
from .policy import POLICY

WEIGHTS = {'CRITICAL': 90, 'HIGH': 65, 'MEDIUM': 35}


def analyze(events: list[Event], semantic: bool = False) -> dict:
    findings = [explain(f) for f in audit(events)]
    rows = []
    counts: dict[str, int] = {}
    detected = set()
    for e in events:
        if e.text is not None:
            text, masks = redact(e.text)
            langs = scripts(e.text)
            detected.update(langs)
            for k, v in masks.items(): counts[k] = counts.get(k, 0) + v
            rows.append({'sequence': e.sequence, 'speaker': e.speaker, 'text': text, 'scripts': langs})
    model_status = assess(rows, semantic)
    reasons = []
    if findings: reasons.append('DETERMINISTIC_FINDINGS')
    if model_status in ('review', 'disabled', 'input_limit', 'busy', 'unavailable'):
        reasons.append('SEMANTIC_' + model_status.upper())
    if 'other' in detected: reasons.append('UNSUPPORTED_SCRIPT')
    weights = [WEIGHTS[f['severity']] for f in findings]
    risk = min(100, max(weights, default=0) + 5 * max(0, len(weights)-1))
    if reasons and not findings: risk = 35
    return {'status': 'FLAGGED' if findings else 'PASS', 'events_submitted': len(events), 'findings': findings,
            'scope': 'phase3-deterministic-audit-and-optional-model-triage', 'policy_version': POLICY.version,
            'risk_score': risk, 'risk_basis': 'heuristic severity; not a probability',
            'review_required': bool(reasons), 'review_reasons': reasons,
            'semantic_status': model_status, 'scripts': sorted(detected), 'redactions': counts,
            'redacted_utterances': rows}
