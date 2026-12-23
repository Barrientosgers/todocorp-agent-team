"""Password hashing and access tokens, using only the Python standard library."""

import hashlib
import hmac
import secrets

# scrypt cost settings (CPU/memory cost, block size, parallelism) and output length.
SCRYPT_N, SCRYPT_R, SCRYPT_P, SCRYPT_DKLEN = 2**14, 8, 1, 32


def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(
        password.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=SCRYPT_DKLEN
    )


def hash_password(password: str) -> str:
    """Return `scrypt$<salt hex>$<hash hex>`; a new random salt every time."""
    salt = secrets.token_bytes(16)
    return f"scrypt${salt.hex()}${_scrypt(password, salt).hex()}"


def verify_password(password: str, stored: str) -> bool:
    parts = stored.split("$")
    if len(parts) != 3 or parts[0] != "scrypt":
        return False
    _, salt_hex, digest_hex = parts
    return hmac.compare_digest(_scrypt(password, bytes.fromhex(salt_hex)).hex(), digest_hex)


# Checked when the username does not exist, so both failures take about the same time.
DUMMY_PASSWORD_HASH = hash_password(secrets.token_hex(16))


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Tokens are stored hashed, so a database leak does not leak working tokens."""
    return hashlib.sha256(token.encode()).hexdigest()
