"""PII masking utilities.

Provides human-readable masked representations of sensitive fields.
Masking is applied before any PII leaves the backend in an API response —
the actual encrypted values in the database are never exposed directly.

Requirements: 3.3, 6.3
Property 11: PII Masking Invariant
"""

from __future__ import annotations


def mask_applicant_name(full_name: str) -> str:
    """Return a masked representation of *full_name*.

    Format: ``"FirstName L."`` — the first token of the name is kept as-is;
    all subsequent tokens are replaced with their initial letter followed by a
    full stop.

    Examples:
        >>> mask_applicant_name("María José Rodríguez López")
        'María J.'
        >>> mask_applicant_name("Juan")
        'Juan'
        >>> mask_applicant_name("  Carlos  Andrés  ")
        'Carlos A.'

    Args:
        full_name: The applicant's full name as stored (plaintext after
            decryption).

    Returns:
        Masked name string.
    """
    if not full_name or not full_name.strip():
        return ""

    tokens = full_name.strip().split()
    if len(tokens) == 1:
        return tokens[0]

    first = tokens[0]
    last_initial = tokens[1][0].upper() if tokens[1] else ""
    return f"{first} {last_initial}."


def mask_rut(rut: str) -> str:
    """Return a masked representation of a Chilean RUT/national ID.

    The last four meaningful characters (ignoring the hyphen and check digit
    separator) are kept; everything before is replaced with asterisks.

    Format: ``"****XXXX"`` where XXXX are the last four characters of the
    digit portion.

    Examples:
        >>> mask_rut("12.345.678-9")
        '****5678'
        >>> mask_rut("12345678-9")
        '****5678'
        >>> mask_rut("1234-5")
        '****1234'

    Args:
        rut: The RUT string as stored (plaintext after decryption). May
            contain dots and a hyphen in Chilean format, or be a plain digit
            string.

    Returns:
        Masked RUT string.
    """
    if not rut or not rut.strip():
        return ""

    # Strip dots and spaces; keep the hyphen so we can strip the check digit.
    cleaned = rut.strip().replace(".", "").replace(" ", "")

    # Remove the check digit (last char after a hyphen, if present).
    if "-" in cleaned:
        digits_part = cleaned.split("-")[0]
    else:
        digits_part = cleaned

    # Keep only digit characters for consistent masking.
    digits = "".join(c for c in digits_part if c.isdigit())

    if not digits:
        return "****"

    visible = digits[-4:] if len(digits) >= 4 else digits
    masked_prefix = "*" * 4
    return f"{masked_prefix}{visible}"
