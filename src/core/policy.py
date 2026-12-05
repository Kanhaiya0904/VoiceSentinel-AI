"""Versioned literal-phrase policies, not a semantic classifier."""
from dataclasses import dataclass
import json
from pathlib import Path
from .language import normalized, intent_codes, protective_statement
from .privacy import redact, canonical, SECRET as PRIVATE_SECRET

@dataclass(frozen=True)
class Rule:
    code: str
    severity: str
    description: str
    phrases: tuple[str, ...]

@dataclass(frozen=True)
class Policy:
    version: str
    rules: tuple[Rule, ...]

EXPECTED = {"CREDENTIAL_REQUEST", "COERCIVE_LANGUAGE", "MISLEADING_GUARANTEE", "PROMPT_INJECTION"}


def normalize(text: str) -> str:
    return normalized(text)


def load_policy(path: Path | None = None) -> Policy:
    data = json.loads((path or Path(__file__).with_name("policy_config.json")).read_text(encoding="utf-8"))
    if not isinstance(data["version"], str) or not data["version"].strip():
        raise ValueError("Invalid policy version")
    rules = []
    for r in data["rules"]:
        if r["code"] not in EXPECTED or r["severity"] not in {"CRITICAL", "HIGH", "MEDIUM"}:
            raise ValueError("Invalid policy rule")
        if not isinstance(r["phrases"], list) or not 1 <= len(r["phrases"]) <= 100:
            raise ValueError("Invalid phrase list")
        if any(not isinstance(p, str) or not 1 <= len(p) <= 200 or not normalize(p) for p in r["phrases"]):
            raise ValueError("Invalid policy phrase")
        if not isinstance(r["description"], str) or not r["description"].strip():
            raise ValueError("Invalid policy description")
        rules.append(Rule(r["code"], r["severity"], r["description"], tuple(normalize(p) for p in r["phrases"])))
    if len(rules) != len(EXPECTED) or {r.code for r in rules} != EXPECTED:
        raise ValueError("Missing or duplicated required rules")
    return Policy(data["version"], tuple(rules))


POLICY = load_policy()
def sensitive(text: str) -> bool:
    return bool(redact(text)[1])


def detect(text: str, speaker: str, verified: bool, consent: bool, policy: Policy = POLICY) -> list[str]:
    normalized = f" {normalize(text)} "
    codes = []
    for rule in policy.rules:
        expected_speaker = "customer" if rule.code == "PROMPT_INJECTION" else "agent"
        if rule.code == "CREDENTIAL_REQUEST" and protective_statement(text):
            continue
        if speaker == expected_speaker and any(f" {p} " in normalized for p in rule.phrases):
            codes.append(rule.code)
    codes.extend(intent_codes(text, speaker))
    if speaker == "agent" and (PRIVATE_SECRET.search(canonical(text)) or (sensitive(text) and not (verified and consent))):
        codes.append("SENSITIVE_DISCLOSURE")
    return list(dict.fromkeys(codes))


def public_policy() -> dict:
    return {"version": POLICY.version, "rules": [{"code": r.code, "severity": r.severity, "description": r.description} for r in POLICY.rules]}
