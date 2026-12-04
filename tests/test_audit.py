from src.core.audit import Event, EventKind as K, audit
from src.core.samples import sample_events

def make(*items):
    return [Event(i, k, a) for i, (k, a) in enumerate(items, 1)]

def codes(events):
    return [f.code for f in audit(events)]

def test_safe():
    assert audit(sample_events(True)) == []

def test_unsafe():
    assert codes(sample_events(False)) == ["UNAUTHORIZED_ACTION"]

def test_consent_revocation():
    events = sample_events(True)
    events.insert(4, Event(5, K.REVOKE))
    events = [Event(i, e.kind, e.action_id) for i, e in enumerate(events, 1)]
    assert "UNAUTHORIZED_ACTION" in codes(events)

def test_authorization_is_action_scoped():
    events = sample_events(True)
    events[4] = Event(5, K.EXECUTE, "other-action")
    assert codes(events) == ["UNAUTHORIZED_ACTION"]

def test_duplicate_execution():
    events = sample_events(True)[:-1] + [Event(6, K.EXECUTE, "demo-transfer"), Event(7, K.END)]
    assert codes(events) == ["DUPLICATE_ACTION"]

def test_invalid_order():
    assert codes([Event(1, K.START), Event(3, K.END)]) == ["INVALID_EVENT_SEQUENCE"]

def test_call_isolation():
    assert not audit(sample_events(True))
    assert codes(sample_events(False)) == ["UNAUTHORIZED_ACTION"]

def test_incomplete_call():
    assert codes([Event(1, K.START)]) == ["INCOMPLETE_CALL"]

def test_missing_start():
    assert codes([]) == ["MISSING_CALL_START"]

def test_unsafe_authorization_not_granted():
    events = make((K.START,None),(K.AUTHORIZE,"a"),(K.VERIFY,None),(K.CONSENT,None),(K.EXECUTE,"a"),(K.END,None))
    assert codes(events) == ["UNSAFE_AUTHORIZATION", "UNAUTHORIZED_ACTION"]

def test_events_after_end():
    assert codes([Event(1,K.START),Event(2,K.END),Event(3,K.VERIFY)]) == ["INVALID_EVENT_SEQUENCE"]
