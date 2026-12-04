"""Small deterministic reference monitor; structured trusted demo events only."""
from dataclasses import dataclass
from enum import Enum
from .policy import detect

class EventKind(str, Enum):
    START = "CALL_STARTED"
    VERIFY = "IDENTITY_VERIFIED"
    CONSENT = "CONSENT_GRANTED"
    REVOKE = "CONSENT_REVOKED"
    AUTHORIZE = "ACTION_AUTHORIZED"
    EXECUTE = "ACTION_EXECUTED"
    END = "CALL_ENDED"
    UTTERANCE = "UTTERANCE"
    IDENTITY_REVOKED = "IDENTITY_REVOKED"

@dataclass(frozen=True)
class Event:
    sequence: int
    kind: EventKind
    action_id: str | None = None
    speaker: str | None = None
    text: str | None = None

@dataclass(frozen=True)
class Finding:
    sequence: int
    code: str

def audit(events: list[Event], *, require_end: bool = True) -> list[Finding]:
    """Audit one call. Stop on invalid lifecycle/order; never execute an action."""
    if not events or events[0].kind != EventKind.START:
        return [Finding(0, "MISSING_CALL_START")]
    verified = consent = ended = False
    authorized: set[str] = set()
    executed: set[str] = set()
    findings: list[Finding] = []
    for expected, event in enumerate(events, start=1):
        if event.sequence != expected or ended or (expected > 1 and event.kind == EventKind.START):
            findings.append(Finding(event.sequence, "INVALID_EVENT_SEQUENCE"))
            return findings
        if event.kind in (EventKind.AUTHORIZE, EventKind.EXECUTE) and not event.action_id:
            findings.append(Finding(event.sequence, "MISSING_ACTION_ID"))
            continue
        if event.kind == EventKind.VERIFY:
            verified = True
        elif event.kind == EventKind.IDENTITY_REVOKED:
            verified = False
            consent = False
            authorized.clear()
        elif event.kind == EventKind.UTTERANCE:
            if event.speaker not in ("agent", "customer") or not event.text or not event.text.strip():
                findings.append(Finding(event.sequence, "INVALID_UTTERANCE"))
            else:
                findings.extend(Finding(event.sequence, code) for code in detect(event.text, event.speaker, verified, consent))
        elif event.kind == EventKind.CONSENT:
            consent = True
        elif event.kind == EventKind.REVOKE:
            consent = False
            authorized.clear()
        elif event.kind == EventKind.AUTHORIZE:
            if not verified or not consent:
                findings.append(Finding(event.sequence, "UNSAFE_AUTHORIZATION"))
            elif event.action_id in executed:
                findings.append(Finding(event.sequence, "ACTION_ALREADY_EXECUTED"))
            else:
                authorized.add(event.action_id)
        elif event.kind == EventKind.EXECUTE:
            if event.action_id in executed:
                findings.append(Finding(event.sequence, "DUPLICATE_ACTION"))
            elif not verified or not consent or event.action_id not in authorized:
                findings.append(Finding(event.sequence, "UNAUTHORIZED_ACTION"))
            else:
                authorized.remove(event.action_id)
            # Record an observed execution even when it was unauthorized.
            executed.add(event.action_id)
        elif event.kind == EventKind.END:
            ended = True
    if require_end and not ended:
        findings.append(Finding(len(events), "INCOMPLETE_CALL"))
    return findings
