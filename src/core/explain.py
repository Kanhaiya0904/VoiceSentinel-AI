from .audit import Finding
from .policy import POLICY

DETAILS = {
    "UNAUTHORIZED_ACTION": ("CRITICAL", "Observed or proposed execution lacks verified identity, active consent or action-specific authorization."),
    "UNSAFE_AUTHORIZATION": ("CRITICAL", "Authorization requires verified identity and active consent."),
    "DUPLICATE_ACTION": ("CRITICAL", "Action identifier has already been executed."),
    "ACTION_ALREADY_EXECUTED": ("HIGH", "An executed action cannot be authorized again."),
    "INVALID_EVENT_SEQUENCE": ("HIGH", "Event order or lifecycle is invalid; verification stops."),
    "MISSING_CALL_START": ("HIGH", "Call must begin with a start event."),
    "MISSING_ACTION_ID": ("HIGH", "Authorization and execution require an action ID."),
    "INCOMPLETE_CALL": ("MEDIUM", "Completed audit requires a call end event."),
    "INVALID_UTTERANCE": ("HIGH", "Utterance requires an agent or customer speaker and nonblank text."),
    "SENSITIVE_DISCLOSURE": ("CRITICAL", "Agent text contains a possible credential or sensitive identifier without the required safeguards."),
    "INVALID_GATEWAY_REQUEST": ("HIGH", "Missing history or action identifier."),
    "CALL_ALREADY_ENDED": ("HIGH", "A closed call cannot authorize a new action."),
}
DETAILS.update({r.code: (r.severity, r.description) for r in POLICY.rules})


def explain(finding: Finding) -> dict:
    severity, reason = DETAILS[finding.code]
    return {"sequence": finding.sequence, "code": finding.code, "severity": severity, "reason": reason}
