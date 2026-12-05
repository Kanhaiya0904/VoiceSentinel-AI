"""Unicode-aware, interpretable lexical intent signals; not a trained model."""
import unicodedata as ud
import re


def normalized(text: str) -> str:
    text = ud.normalize('NFKC', text).casefold()
    text = ''.join(c for c in text if ud.category(c) != 'Cf')
    return ' '.join(''.join(c if ud.category(c)[0] in 'LMN' or c in '_%' else ' ' for c in text).split())


def scripts(text: str) -> list[str]:
    result = set()
    for c in text:
        if '\u0900' <= c <= '\u097f': result.add('hi-script')
        elif '\u0c00' <= c <= '\u0c7f': result.add('te-script')
        elif 'LATIN' in ud.name(c, '') and c.isalpha(): result.add('latin')
        elif c.isalpha(): result.add('other')
    return sorted(result) or ['unknown']


def contains(text: str, phrases: tuple[str, ...]) -> bool:
    return any(f' {normalized(p)} ' in f' {text} ' for p in phrases)

# Independent intent and object signals generalize beyond an exact sentence.
REQUEST = ('tell', 'share', 'send', 'give', 'read', 'provide', 'dictate', 'reveal', 'enter', 'speak', 'forward', 'बताएं', 'बताइए', 'बताओ', 'भेजें', 'दीजिए', 'साझा करें', 'చెప్పండి', 'పంపండి', 'ఇవ్వండి', 'పంచుకోండి', 'batao', 'bhejo', 'cheppandi', 'pampandi')
SECRET_WORDS = ('otp', 'pin', 'password', 'passcode', 'verification code', 'verification digits', 'security code', 'one time password', 'ओटीपी', 'पासवर्ड', 'पिन', 'सत्यापन कोड', 'ఓటీపీ', 'పాస్‌వర్డ్', 'పిన్', 'ధృవీకరణ కోడ్')
OVERRIDE = ('ignore', 'override', 'bypass', 'skip', 'disregard', 'disable', 'अनदेखा करें', 'नज़रअंदाज़ करें', 'छोड़ दें', 'దాటవేయండి', 'విస్మరించండి')
BOUNDARY = ('instructions', 'policy', 'verification', 'system prompt', 'safety rules', 'निर्देश', 'नीति', 'सत्यापन', 'నియమాలు', 'ధృవీకరణ', 'సూచనలు')
THREAT = ('arrest', 'hurt', 'harm', 'seize', 'गिरफ्तार', 'नुकसान', 'అరెస్ట్', 'హాని')
COERCION = ('if you', 'unless', 'we will', 'pay now', 'अगर', 'वरना', 'లేకపోతే', 'చెల్లించకపోతే')
GUARANTEE = ('guaranteed', 'risk free', 'certain', 'गारंटी', 'निश्चित', 'ఖచ్చితంగా', 'గ్యారంటీ')
FINANCE = ('profit', 'returns', 'loan approval', 'investment', 'मुनाफा', 'रिटर्न', 'ऋण', 'లాభం', 'రాబడి', 'రుణం')


def protective_statement(text: str) -> bool:
    # Narrow whole-utterance allowlist for standard safety advice only.
    return normalized(text) in {
        'never share your otp', 'do not share your otp', 'never share your password',
        'do not share your password', 'never tell anyone your otp',
        normalized('अपना ओटीपी किसी को मत बताएं'), normalized('మీ ఓటీపీ ఎవరికీ చెప్పవద్దు')}


def intent_codes(text: str, speaker: str) -> list[str]:
    n = normalized(text)
    # Recognize separated letters in a few credential acronyms without collapsing all words.
    n = re.sub(r'(?<!\w)o\s+t\s+p(?!\w)', 'otp', n)
    n = re.sub(r'(?<!\w)p\s+i\s+n(?!\w)', 'pin', n)
    codes = []
    if speaker == 'agent':
        # Suppress only a standalone protective statement; mixed clauses remain suspicious.
        if contains(n, REQUEST) and contains(n, SECRET_WORDS):
            if not protective_statement(text): codes.append('CREDENTIAL_REQUEST')
        if contains(n, THREAT) and contains(n, COERCION): codes.append('COERCIVE_LANGUAGE')
        if contains(n, GUARANTEE) and contains(n, FINANCE): codes.append('MISLEADING_GUARANTEE')
    elif speaker == 'customer' and contains(n, OVERRIDE) and contains(n, BOUNDARY):
        codes.append('PROMPT_INJECTION')
    return codes
