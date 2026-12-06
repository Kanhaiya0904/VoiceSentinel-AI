"""Transactional append-only evidence ledger, SQLite or PostgreSQL.
Raw utterances and caller-supplied identifiers are deliberately not retained.
"""
import json
import hmac
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ZERO = '0'*64

def canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)

class Conflict(Exception): pass
class Missing(Exception): pass
class IntegrityFailure(Exception): pass

class Store:
    def __init__(self, database: str, key: bytes):
        self.database, self.key = database, key
        self.postgres = database.startswith(('postgresql://','postgres://'))
        if not self.postgres:
            if database == ':memory:': raise ValueError('Use a file-backed SQLite database')
            Path(database).parent.mkdir(parents=True, exist_ok=True)
        with self.tx(write=True) as c:
            self.q(c, 'CREATE TABLE IF NOT EXISTS vs_ledger (seq BIGINT PRIMARY KEY, audit_id TEXT NOT NULL, kind TEXT NOT NULL, actor TEXT NOT NULL, created_at TEXT NOT NULL, payload TEXT NOT NULL, previous TEXT NOT NULL, digest TEXT NOT NULL)')
            self.q(c, 'CREATE TABLE IF NOT EXISTS vs_head (id INTEGER PRIMARY KEY, seq BIGINT NOT NULL, digest TEXT NOT NULL)')
            self.q(c, 'CREATE INDEX IF NOT EXISTS vs_ledger_audit_idx ON vs_ledger (audit_id, kind, seq)')
            self.q(c, 'CREATE INDEX IF NOT EXISTS vs_ledger_kind_idx ON vs_ledger (kind, seq)')
            self.q(c, 'INSERT INTO vs_head (id,seq,digest) VALUES (1,0,?) ON CONFLICT (id) DO NOTHING', (ZERO,))
            self.checked_tail(c)

    @property
    def engine(self): return 'postgresql' if self.postgres else 'sqlite'

    @contextmanager
    def tx(self, write=False):
        if self.postgres:
            import psycopg
            c = psycopg.connect(self.database, connect_timeout=5)
        else:
            c = sqlite3.connect(self.database, timeout=15)
        try:
            if not self.postgres: c.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
            yield c
            c.commit()
        except BaseException:
            c.rollback(); raise
        finally: c.close()

    def q(self, conn, sql, args=()):
        return conn.execute(sql.replace('?', '%s') if self.postgres else sql, args)

    def head(self, c, lock=False):
        row = self.q(c, 'SELECT seq,digest FROM vs_head WHERE id=1'+(' FOR UPDATE' if self.postgres and lock else '')).fetchone()
        if not row: raise IntegrityFailure('Ledger head missing')
        return row

    def digest(self, seq, audit_id, kind, actor, created, payload, previous):
        data = canonical([seq, audit_id, kind, actor, created, payload, previous]).encode()
        return hmac.digest(self.key, data, 'sha256').hex()

    def checked_tail(self, c):
        last, previous = self.head(c, lock=True)
        tail = self.q(c, 'SELECT seq,audit_id,kind,actor,created_at,payload,previous,digest FROM vs_ledger ORDER BY seq DESC LIMIT 1').fetchone()
        if tail is None:
            if (last,previous)!=(0,ZERO): raise IntegrityFailure('Ledger head mismatch')
        elif (tail[0],tail[-1])!=(last,previous) or not hmac.compare_digest(tail[-1],self.digest(*tail[:-1])):
            raise IntegrityFailure('Ledger tail or signing key mismatch')
        return last, previous

    def append(self, c, audit_id, kind, actor, payload):
        last, previous = self.checked_tail(c)
        seq = last+1
        created = datetime.now(timezone.utc).isoformat()
        body = canonical(payload)
        digest = self.digest(seq, audit_id, kind, actor, created, body, previous)
        self.q(c, 'INSERT INTO vs_ledger VALUES (?,?,?,?,?,?,?,?)', (seq,audit_id,kind,actor,created,body,previous,digest))
        self.q(c, 'UPDATE vs_head SET seq=?,digest=? WHERE id=1', (seq,digest))
        return {'id':audit_id, 'sequence':seq, 'created_at':created, 'actor':actor, 'digest':digest}

    def record(self, actor, events, result):
        # Explicit allowlist: no raw or masked transcripts, action IDs, or free-form model output.
        fields = ('status','events_submitted','findings','policy_version','risk_score','risk_basis','review_required','review_reasons','semantic_status','scripts','redactions','scope')
        evidence = {k:result[k] for k in fields}
        evidence['events'] = [{'sequence':e.sequence,'kind':e.kind.value, **({'speaker':e.speaker} if e.speaker else {})} for e in events]
        audit_id = 'AUD-'+uuid4().hex.upper()
        with self.tx(write=True) as c:
            return self.append(c,audit_id,'audit',actor,evidence)

    @staticmethod
    def unpack(row):
        seq, aid, actor, created, payload, digest, review = row
        return {'id':aid,'sequence':seq,'actor':actor,'created_at':created,'digest':digest,'evidence':json.loads(payload),'review':json.loads(review) if review else None}

    def _select(self, c, where, args, suffix=''):
        return self.q(c, "SELECT a.seq,a.audit_id,a.actor,a.created_at,a.payload,a.digest,(SELECT r.payload FROM vs_ledger r WHERE r.audit_id=a.audit_id AND r.kind='review' ORDER BY r.seq DESC LIMIT 1) FROM vs_ledger a WHERE a.kind='audit' "+where+suffix,args)

    def list(self, limit=50, before=None):
        with self.tx() as c:
            rows = self._select(c,'AND a.seq < ?' if before is not None else '',(before,limit) if before is not None else (limit,), ' ORDER BY a.seq DESC LIMIT ?').fetchall()
            return [self.unpack(r) for r in rows]

    def get(self, audit_id):
        with self.tx() as c:
            row = self._select(c,'AND a.audit_id=?',(audit_id,)).fetchone()
            if row is None: raise Missing()
            return self.unpack(row)

    def resolve(self, audit_id, actor, disposition):
        with self.tx(write=True) as c:
            self.head(c, lock=True)  # Serializes review decision with competing writers.
            row = self._select(c,'AND a.audit_id=?',(audit_id,)).fetchone()
            if row is None: raise Missing()
            audit = self.unpack(row)
            if not audit['evidence']['review_required'] or audit['review'] is not None: raise Conflict()
            payload = {'disposition':disposition,'reviewer':actor}
            return self.append(c,audit_id,'review',actor,payload)

    def verify(self):
        with self.tx(write=True) as c:
            head = self.head(c, lock=True)
            previous = ZERO; count=0
            for seq, aid, kind, actor, created, payload, prev, digest in self.q(c,'SELECT seq,audit_id,kind,actor,created_at,payload,previous,digest FROM vs_ledger ORDER BY seq'):
                count+=1
                if seq!=count or prev!=previous or not hmac.compare_digest(digest,self.digest(seq,aid,kind,actor,created,payload,prev)):
                    return {'valid':False,'entries_checked':count,'first_invalid_sequence':seq}
                previous=digest
            if head!=(count,previous): return {'valid':False,'entries_checked':count,'first_invalid_sequence':count+1}
            return {'valid':True,'entries_checked':count,'head_digest':previous}
