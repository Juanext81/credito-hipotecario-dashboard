"""Unit tests for PII encryption/decryption (crypto.py)."""

import os
import pytest
from cryptography.fernet import Fernet


def setup_test_key():
    """Set a valid Fernet key for tests."""
    key = Fernet.generate_key().decode()
    os.environ["PII_ENCRYPTION_KEY"] = key


def test_encrypt_decrypt_roundtrip():
    setup_test_key()
    # Clear cached Fernet instance.
    from app.utils import crypto
    crypto._get_fernet.cache_clear()

    from app.utils.crypto import encrypt_pii, decrypt_pii
    plaintext = "María José Rodríguez López"
    ciphertext = encrypt_pii(plaintext)
    assert isinstance(ciphertext, bytes)
    assert decrypt_pii(ciphertext) == plaintext


def test_different_plaintexts_produce_different_ciphertexts():
    setup_test_key()
    from app.utils import crypto
    crypto._get_fernet.cache_clear()

    from app.utils.crypto import encrypt_pii
    ct1 = encrypt_pii("NameOne")
    ct2 = encrypt_pii("NameTwo")
    assert ct1 != ct2


def test_missing_key_raises():
    del os.environ["PII_ENCRYPTION_KEY"]
    from app.utils import crypto
    crypto._get_fernet.cache_clear()

    with pytest.raises(RuntimeError, match="PII_ENCRYPTION_KEY"):
        from app.utils.crypto import encrypt_pii
        encrypt_pii("test")
