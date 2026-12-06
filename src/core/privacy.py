"""Best-effort masking of common structured identifiers, not anonymization proof."""
import re
import unicodedata as ud

EMAIL = re.compile(r'(?<![\w.])[\w.+-]+@[\w-]+(?:\.[\w-]+)+', re.ASCII)
SECRET = re.compile(r'(?i)\b(?:otp|pin|password|passcode|verification code)\s*(?:(?:is|equals)\s+|[:=]\s*)([^\s,;!?]+)')
# Deliberately mask all runs of four or more decimal digits, including grouped numbers.
NUMBER = re.compile(r'(?<!\d)\d(?:[ \t().-]*\d){3,}(?!\d)')
PAN = re.compile(r'(?<![A-Z0-9])[A-Z]{5}\d{4}[A-Z](?![A-Z0-9])', re.I | re.ASCII)


def canonical(text: str) -> str:
    if text.isascii():
        return text
    return ''.join(c for c in ud.normalize('NFKC', text) if ud.category(c) != 'Cf')


def redact(text: str) -> tuple[str, dict[str, int]]:
    text = canonical(text)
    counts = {}
    for label, pattern in [('EMAIL', EMAIL), ('PAN', PAN), ('SECRET', SECRET), ('NUMBER', NUMBER)]:
        text, count = pattern.subn(f'[{label}_REDACTED]', text)
        if count: counts[label] = count
    return text, counts
