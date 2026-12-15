"""Unit tests for PII masking utilities (masking.py).

Property 11: PII Masking Invariant
Requirements: 3.3, 6.3
"""

import pytest
from app.utils.masking import mask_applicant_name, mask_rut


class TestMaskApplicantName:
    def test_two_token_name(self):
        assert mask_applicant_name("María José") == "María J."

    def test_four_token_name(self):
        assert mask_applicant_name("Carlos Andrés Pérez Vega") == "Carlos A."

    def test_single_token_name(self):
        assert mask_applicant_name("Juan") == "Juan"

    def test_extra_whitespace(self):
        assert mask_applicant_name("  Carlos  Andrés  ") == "Carlos A."

    def test_empty_string(self):
        assert mask_applicant_name("") == ""


class TestMaskRut:
    def test_full_format_with_dots(self):
        assert mask_rut("12.345.678-9") == "****5678"

    def test_format_without_dots(self):
        assert mask_rut("12345678-9") == "****5678"

    def test_short_rut(self):
        result = mask_rut("1234-5")
        assert result.startswith("****")

    def test_empty(self):
        assert mask_rut("") == ""

    def test_starts_with_four_asterisks(self):
        result = mask_rut("12.345.678-9")
        assert result[:4] == "****"
