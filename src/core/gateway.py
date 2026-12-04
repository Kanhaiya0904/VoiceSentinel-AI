"""Stateless preflight for trusted synthetic event history; no side effects."""
from .audit import Event, EventKind, Finding, audit


def preflight(history: list[Event], action_id: str) -> list[Finding]:
    if not history or not isinstance(action_id, str) or not action_id.strip():
        return [Finding(0, "INVALID_GATEWAY_REQUEST")]
    if any(e.kind == EventKind.END for e in history):
        return [Finding(len(history), "CALL_ALREADY_ENDED")]
    # Reuse the same transition rules as the retrospective verifier.
    candidate = Event(len(history) + 1, EventKind.EXECUTE, action_id)
    return audit([*history, candidate], require_end=False)
