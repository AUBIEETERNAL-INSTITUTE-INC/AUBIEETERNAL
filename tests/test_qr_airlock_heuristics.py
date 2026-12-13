"""QR Airlock lookalike check: a swapped-letter brand domain is flagged even when the brand has an 'l' in it."""
import pytest

from tools.qr_airlock.heuristics import analyze_url


@pytest.mark.parametrize("host", ["g00gle.com", "paypa1.com", "amaz0n.com", "micr0soft.com", "netf1ix.com", "we11sfarg0.com"])
def test_swapped_letter_brand_domains_are_flagged(host):
    assert "brand_lookalike" in analyze_url(f"https://{host}/").codes


@pytest.mark.parametrize("host", ["google.com", "paypal.com", "example.org"])
def test_real_or_unrelated_domains_are_not_flagged(host):
    assert "brand_lookalike" not in analyze_url(f"https://{host}/").codes
