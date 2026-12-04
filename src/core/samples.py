from .audit import Event, EventKind as K

def sample_events(safe: bool) -> list[Event]:
    items = [(K.START, None)]
    if safe:
        items += [(K.VERIFY, None), (K.CONSENT, None), (K.AUTHORIZE, "demo-transfer")]
    items += [(K.EXECUTE, "demo-transfer"), (K.END, None)]
    return [Event(i, kind, action) for i, (kind, action) in enumerate(items, 1)]
