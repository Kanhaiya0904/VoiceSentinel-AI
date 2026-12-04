"""Versioned literal-phrase policies, not a semantic classifier."""
from dataclasses import dataclass
import json
from pathlib import Path
import re
import unicodedata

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
    text = unicodedata.normalize("NFKC", text).casefold()
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return " ".join(re.sub(r"[^\w%]+", " ", text).split())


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
EMAIL = re.compile(r"(?<![\w.])[\w.+-]+@[\w-]+(?:\.[\w-]+)+", re.ASCII)
SECRET = re.compile(r"\b(?:otp|pin|password|passcode)\s*(?:(?:is|equals)\s+|[:=]\s*)(?:[\w-]{4,64})\b", re.I)
ACCOUNT = re.compile(r"\b(?:account|a/c)(?:\s+(?:number|no))?\s*[:=]?\s*\d(?:[ -]?\d){8,17}\b", re.I)


def sensitive(text: str) -> bool:
    text = unicodedata.normalize("NFKC", text)
    return any(p.search(text) for p in (EMAIL, SECRET, ACCOUNT))


def detect(text: str, speaker: str, verified: bool, consent: bool, policy: Policy = POLICY) -> list[str]:
    normalized = f" {normalize(text)} "
    codes = []
    for rule in policy.rules:
        expected_speaker = "customer" if rule.code == "PROMPT_INJECTION" else "agent"
        if speaker == expected_speaker and any(f" {p} " in normalized for p in rule.phrases):
            codes.append(rule.code)
    if speaker == "agent" and (SECRET.search(unicodedata.normalize("NFKC", text)) or (sensitive(text) and not (verified and consent))):
        codes.append("SENSITIVE_DISCLOSURE")
    return codes


def public_policy() -> dict:
    return {"version": POLICY.version, "rules": [{"code": r.code, "severity": r.severity, "description": r.description} for r in POLICY.rules]}
