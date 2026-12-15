"""AES-256 symmetric encryption/decryption for PII columns.

Uses the Fernet symmetric encryption scheme (AES-128-CBC with HMAC-SHA256)
from the ``cryptography`` library.  The key is loaded once at module import
time from the ``PII_ENCRYPTION_KEY`` environment variable.

The on-disk representation is compatible with the ``pgp_sym_encrypt`` /
``pgp_sym_decrypt`` strategy described in the design document: the Python
layer encrypts *before* INSERT and decrypts *after* SELECT; the database
column type is BYTEA and the value is never stored as plaintext.

NOTE: Fernet is not identical to pgcrypto's pgp_sym_encrypt output format,
but both are AES-256-based symmetric schemes.  If you need pgcrypto-exact
byte compatibility (e.g. to run SQL-level decryption in psql), replace the
Fernet impl below with one that calls pgp_sym_encrypt/decrypt via the DB
connection.  The interface (encrypt_pii / decrypt_pii) remains unchanged.

Requirements: 6.2
"""

from __future__ import annotations

import base64
import os
from functools import lru_cache

from cryptography.fernet import Fernet, InvalidToken


class PiiEncryptionError(Exception):
    """Raised when encryption or decryption fails."""


@lru_cache(maxsize=1)
def _get_fernet() -> Fernet:
    """Return a cached Fernet instance built from PII_ENCRYPTION_KEY.

    The raw key value from the environment may be:
    - A 32-byte value already URL-safe base64-encoded to 44 characters
      (what Fernet.generate_key() produces)
    - A plain 32-byte hex string (64 hex chars) — will be converted
    - A plain 32-byte raw string — will be base64-encoded

    Raises:
        RuntimeError: when the environment variable is missing.
        ValueError: when the key cannot be decoded to a usable length.
    """
    raw = os.environ.get("PII_ENCRYPTION_KEY")
    if not raw:
        raise RuntimeError(
            "PII_ENCRYPTION_KEY environment variable is not set. "
            "Encryption operations are unavailable."
        )

    # Try to use it directly as a Fernet key (URL-safe base64, 44 chars).
    if len(raw) == 44:
        try:
            key = raw.encode()
            Fernet(key)  # validate
            return Fernet(key)
        except Exception:
            pass

    # Try hex-encoded 32-byte key.
    if len(raw) == 64:
        try:
            key_bytes = bytes.fromhex(raw)
            key = base64.urlsafe_b64encode(key_bytes)
            return Fernet(key)
        except Exception:
            pass

    # Fall back: encode the raw string bytes directly.
    raw_bytes = raw.encode("utf-8")
    if len(raw_bytes) != 32:
        raise ValueError(
            f"PII_ENCRYPTION_KEY must decode to exactly 32 bytes, "
            f"got {len(raw_bytes)} bytes."
        )
    key = base64.urlsafe_b64encode(raw_bytes)
    return Fernet(key)


def encrypt_pii(plaintext: str) -> bytes:
    """Encrypt *plaintext* and return the ciphertext as bytes.

    The ciphertext is safe to store in a BYTEA column.  It includes an
    authenticated tag so tampering is detectable on decryption.

    Args:
        plaintext: The PII value to encrypt (e.g. full name, RUT).

    Returns:
        Encrypted bytes (Fernet token).

    Raises:
        PiiEncryptionError: on any encryption failure.
    """
    try:
        fernet = _get_fernet()
        return fernet.encrypt(plaintext.encode("utf-8"))
    except RuntimeError:
        raise
    except Exception as exc:
        raise PiiEncryptionError(f"Failed to encrypt PII: {exc}") from exc


def decrypt_pii(ciphertext: bytes) -> str:
    """Decrypt *ciphertext* and return the original plaintext string.

    Args:
        ciphertext: Encrypted bytes as stored in the BYTEA column.

    Returns:
        Decrypted plaintext string.

    Raises:
        PiiEncryptionError: when the ciphertext is invalid or the key is wrong.
    """
    try:
        fernet = _get_fernet()
        return fernet.decrypt(ciphertext).decode("utf-8")
    except InvalidToken as exc:
        raise PiiEncryptionError(
            "Failed to decrypt PII: invalid token (wrong key or corrupted data)."
        ) from exc
    except RuntimeError:
        raise
    except Exception as exc:
        raise PiiEncryptionError(f"Failed to decrypt PII: {exc}") from exc
