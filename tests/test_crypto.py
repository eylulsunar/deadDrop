import pytest
from cryptography.fernet import InvalidToken

from src.crypto import (
    decrypt_text,
    encrypt_text,
    hash_passphrase,
    verify_passphrase,
)


def test_encrypt_and_decrypt_roundtrip():
    secret = "gizli-api-anahtari-123"
    cipher = encrypt_text(secret)
    assert cipher != secret
    assert decrypt_text(cipher) == secret


def test_encrypt_produces_different_ciphertexts():
    secret = "ayni-metin"
    first = encrypt_text(secret)
    second = encrypt_text(secret)
    assert first != second


def test_decrypt_tampered_ciphertext_raises():
    cipher = encrypt_text("orijinal")
    tampered = cipher[:-4] + "XXXX"
    with pytest.raises(InvalidToken):
        decrypt_text(tampered)


def test_passphrase_hash_and_verify():
    stored = hash_passphrase("guclu-parola")
    assert stored != "guclu-parola"
    assert verify_passphrase("guclu-parola", stored) is True
    assert verify_passphrase("yanlis-parola", stored) is False


def test_verify_passphrase_malformed_hash():
    assert verify_passphrase("herhangi-bir-sey", "gecersiz-format") is False
