import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_hasher = PasswordHasher()
_DUMMY_HASH = _hasher.hash("senha-ficticia-para-igualar-tempo")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def burn_password_verification(password: str) -> None:
    """Gasta o mesmo tempo de uma verificação real quando o usuário não existe."""
    verify_password(_DUMMY_HASH, password)


def password_needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode()).hexdigest()


def generate_token() -> tuple[str, str]:
    """Retorna (token_bruto, hash). Somente o hash é persistido."""
    raw = secrets.token_urlsafe(32)
    return raw, hash_token(raw)
