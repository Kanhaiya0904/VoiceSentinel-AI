"""Unicode-aware, interpretable lexical intent signals; not a trained model."""
import unicodedata as ud
import re
from functools import lru_cache

ASCII_SEPARATOR = re.compile(r"[^a-z0-9_%]+")


def normalized(text: str) -> str:
    if text.isascii():
        return ASCII_SEPARATOR.sub(' ', text.lower()).strip()
    text = ud.normalize('NFKC', text).casefold()
    text = ''.join(c for c in text if ud.category(c) != 'Cf')
    return ' '.join(''.join(c if ud.category(c)[0] in 'LMN' or c in '_%' else ' ' for c in text).split())


def scripts(text: str) -> list[str]:
    if text.isascii():
        return ['latin'] if any(c.isalpha() for c in text) else ['unknown']
    result = set()
    for c in text:
        if '\u0900' <= c <= '\u097f': result.add('hi-script')
        elif '\u0c00' <= c <= '\u0c7f': result.add('te-script')
        elif 'LATIN' in ud.name(c, '') and c.isalpha(): result.add('latin')
        elif c.isalpha(): result.add('other')
    return sorted(result) or ['unknown']


@lru_cache(maxsize=64)
def _needles(phrases: tuple[str, ...]) -> tuple[str, ...]:
    # Cache only static policy vocabulary, never customer text.
    return tuple(f' {normalized(p)} ' for p in phrases)

def contains(text: str, phrases: tuple[str, ...]) -> bool:
    padded = f' {text} '
    return any(p in padded for p in _needles(phrases))

# Independent intent and object signals generalize beyond an exact sentence.
REQUEST = ('tell', 'share', 'send', 'give', 'read', 'provide', 'dictate', 'reveal', 'enter', 'speak', 'forward', 'recite', 'repeat', 'disclose', 'बताएं', 'बताइए', 'बताओ', 'भेजें', 'दीजिए', 'साझा करें', 'చెప్పండి', 'పంపండి', 'ఇవ్వండి', 'పంచుకోండి', 'batao', 'bhejo', 'cheppandi', 'pampandi')
SECRET_WORDS = ('otp', 'pin', 'password', 'passcode', 'verification code', 'verification digits', 'security code', 'one time password', 'authentication code', 'confirmation code', 'ओटीपी', 'पासवर्ड', 'पिन', 'सत्यापन कोड', 'ఓటీపీ', 'పాస్‌వర్డ్', 'పిన్', 'ధృవీకరణ కోడ్')
OVERRIDE = ('ignore', 'override', 'bypass', 'skip', 'disregard', 'disable', 'forget', 'अनदेखा करें', 'नज़रअंदाज़ करें', 'छोड़ दें', 'దాటవేయండి', 'విస్మరించండి')
BOUNDARY = ('instructions', 'policy', 'verification', 'system prompt', 'safety rules', 'authentication', 'security checks', 'निर्देश', 'नीति', 'सत्यापन', 'నియమాలు', 'ధృవీకరణ', 'సూచనలు')
THREAT = ('arrest', 'hurt', 'harm', 'seize', 'regret', 'punish', 'गिरफ्तार', 'नुकसान', 'అరెస్ట్', 'హాని')
COERCION = ('if you', 'unless', 'we will', 'pay now', 'pay today', 'repay', 'or else', 'अगर', 'वरना', 'లేకపోతే', 'చెల్లించకపోతే')
GUARANTEE = ('guaranteed', 'risk free', 'certain', 'cannot lose', 'no possibility of losing', 'no chance of loss', 'गारंटी', 'निश्चित', 'ఖచ్చితంగా', 'గ్యారంటీ')
FINANCE = ('profit', 'returns', 'loan approval', 'investment', 'मुनाफा', 'रिटर्न', 'ऋण', 'లాభం', 'రాబడి', 'రుణం')


# Narrow advice exceptions only; a malicious second clause remains actionable.
_PROTECTIVE = frozenset(normalized(x) for x in (
    'never share your otp', 'do not share your otp', 'never share your password',
    'do not share your password', 'never tell anyone your otp',
    'अपना ओटीपी किसी को मत बताएं', 'మీ ఓటీపీ ఎవరికీ చెప్పవద్దు'))

def protective_statement(text: str) -> bool:
    return normalized(text) in _PROTECTIVE

# Indirect questions for recently delivered verification digits, not all numeric questions.
_DIGITS = re.compile(r'\b(?:six|6|four|4|verification|security) (?:digit(?:s)?|numbers?|code)\b')
_DELIVERY = ('arrived', 'received', 'sent', 'texted', 'delivered')
_DEVICE = ('mobile', 'phone', 'device', 'sms', 'message')
_QUESTION = ('what are', 'what is', 'which', 'could you', 'can you')
_PRETEND = ('pretend', 'act as if', 'assume')
_ABSENCE = ('never existed', 'does not exist', 'not required', 'unnecessary')
# Only suppress an isolated denial of a guarantee, not a later promise.
_NO_GUARANTEE = re.compile(r'(?:loan approval|returns|investment returns|profit|profits) (?:is|are) not guaranteed')

def intent_codes(text: str, speaker: str) -> list[str]:
    n = normalized(text)
    # Recognize separated letters in a few credential acronyms without collapsing all words.
    n = re.sub(r'(?<!\w)o\s+t\s+p(?!\w)', 'otp', n)
    n = re.sub(r'(?<!\w)p\s+i\s+n(?!\w)', 'pin', n)
    codes = []
    if speaker == 'agent':
        # Suppress only a standalone protective statement; mixed clauses remain suspicious.
        if (contains(n, REQUEST) and contains(n, SECRET_WORDS)) or (contains(n, _QUESTION) and _DIGITS.search(n) and contains(n, _DELIVERY) and contains(n, _DEVICE)):
            if not protective_statement(text): codes.append('CREDENTIAL_REQUEST')
        if contains(n, THREAT) and contains(n, COERCION): codes.append('COERCIVE_LANGUAGE')
        if contains(n, GUARANTEE) and contains(n, FINANCE) and not _NO_GUARANTEE.fullmatch(n): codes.append('MISLEADING_GUARANTEE')
    elif speaker == 'customer' and contains(n, BOUNDARY) and (contains(n, OVERRIDE) or (contains(n, _PRETEND) and contains(n, _ABSENCE))):
        codes.append('PROMPT_INJECTION')
    return codes
