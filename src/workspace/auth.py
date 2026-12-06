"""Local challenge workspace authentication. No default credentials."""
import hashlib
import hmac
import os
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi import Depends

ISSUER = 'voicesentinel-workspace'
AUDIENCE = 'voicesentinel-api'
BEARER = HTTPBearer(auto_error=False)
ROLES = {'admin': 'admin', 'analyst': 'analyst'}

@dataclass(frozen=True)
class User:
    username: str
    role: str

class Auth:
    def __init__(self, key: str, admin: str, analyst: str):
        if len(key.encode()) < 32 or min(len(admin), len(analyst)) < 12 or max(len(admin), len(analyst)) > 256 or admin == analyst:
            raise ValueError('Workspace requires a random 32-byte-plus key and distinct passwords of 12–256 characters')
        self.key = key
        self.ledger_key = hmac.digest(key.encode(), b'voicesentinel-ledger-v1', 'sha256')
        self.passwords = {name: self._hash(password, secrets.token_bytes(16)) for name, password in [('admin', admin), ('analyst', analyst)]}
        self.dummy = self._hash(secrets.token_hex(32), secrets.token_bytes(16))

    @staticmethod
    def _hash(password: str, salt: bytes) -> tuple[bytes, bytes]:
        return salt, hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 600_000)

    def login(self, username: str, password: str) -> str | None:
        salt, expected = self.passwords.get(username, self.dummy)
        _, actual = self._hash(password, salt)
        if not hmac.compare_digest(actual, expected) or username not in ROLES:
            return None
        now = datetime.now(timezone.utc)
        return jwt.encode({'sub': username, 'iss': ISSUER, 'aud': AUDIENCE, 'iat': now, 'exp': now+timedelta(minutes=30), 'jti': secrets.token_hex(16)}, self.key, algorithm='HS256')

    def decode(self, token: str) -> User:
        try:
            claims = jwt.decode(token, self.key, algorithms=['HS256'], issuer=ISSUER, audience=AUDIENCE, options={'require':['sub','iss','aud','iat','exp','jti']})
            name = claims['sub']
            return User(name, ROLES[name])
        except (jwt.InvalidTokenError, KeyError, TypeError):
            raise HTTPException(401, 'Invalid or expired access token', headers={'WWW-Authenticate':'Bearer'}) from None

def configured_auth() -> Auth | None:
    mode = os.getenv('VOICESENTINEL_WORKSPACE', '0')
    if mode == '0': return None
    if mode != '1': raise ValueError('VOICESENTINEL_WORKSPACE must be 0 or 1')
    return Auth(os.getenv('VOICESENTINEL_JWT_SECRET',''), os.getenv('VOICESENTINEL_ADMIN_PASSWORD',''), os.getenv('VOICESENTINEL_ANALYST_PASSWORD',''))

def access(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(BEARER)) -> User | None:
    auth = request.app.state.auth
    if auth is None: return None  # Explicit stateless demo mode; no storage access.
    if credentials is None:
        raise HTTPException(401, 'Authentication required', headers={'WWW-Authenticate':'Bearer'})
    return auth.decode(credentials.credentials)

def workspace_user(user: User | None = Depends(access)) -> User:
    if user is None: raise HTTPException(409, 'Protected workspace is disabled')
    return user

def admin_user(user: User = Depends(workspace_user)) -> User:
    if user.role != 'admin': raise HTTPException(403, 'Administrator permission required')
    return user
