import hashlib
import hmac
import secrets

from cryptography.fernet import Fernet

from src.config import ENCRYPTION_KEY

_fernet = Fernet(ENCRYPTION_KEY.encode("utf-8"))


def encrypt_text(plain_text: str) -> str:
    return _fernet.encrypt(plain_text.encode("utf-8")).decode("utf-8")


def decrypt_text(cipher_text: str) -> str:
    return _fernet.decrypt(cipher_text.encode("utf-8")).decode("utf-8")


def hash_passphrase(passphrase: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        passphrase.encode("utf-8"),
        salt.encode("utf-8"),
        100_000,
    )
    return f"{salt}${dk.hex()}"


def verify_passphrase(passphrase: str, stored_hash: str) -> bool:
    try:
        salt, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        passphrase.encode("utf-8"),
        salt.encode("utf-8"),
        100_000,
    )
    return hmac.compare_digest(dk.hex(), expected_hex)
