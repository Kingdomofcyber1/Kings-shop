#!/usr/bin/env python3
"""Offline tests: network is mocked; guards and caching are exercised."""
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ["KINGS_FREE_API_CACHE"] = tempfile.mkdtemp(prefix="kfa-test-")
import kings_free_apis as kfa  # noqa: E402


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def fake_urlopen_factory(payload, counter):
    def _open(req, timeout=None):
        counter.append(req.full_url)
        body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        return FakeResp(body)
    return _open


class GuardTests(unittest.TestCase):
    def test_qr_rejects_credentials(self):
        with self.assertRaises(kfa.FreeAPIError):
            kfa.qr_png("https://user:pass@example.com/")

    def test_ip_needs_consent(self):
        with self.assertRaises(kfa.FreeAPIError):
            kfa.ip_country("8.8.8.8")

    def test_translate_needs_public_flag(self):
        with self.assertRaises(kfa.FreeAPIError):
            kfa.translate_public_text("hello")

    def test_iconify_safe_sets_only(self):
        with self.assertRaises(kfa.FreeAPIError):
            kfa.iconify_search("cart", prefix="fa6-free")

    def test_domain_validation(self):
        with self.assertRaises(kfa.FreeAPIError):
            kfa.email_domain_check("not a domain!!")


class CacheTests(unittest.TestCase):
    def test_second_call_uses_cache(self):
        calls = []
        payload = {"rates": {"EGP": 54.09}, "time_last_update_utc": "x"}
        with mock.patch.object(kfa.urllib.request, "urlopen",
                               fake_urlopen_factory(payload, calls)):
            first = kfa.usd_rates()
            second = kfa.usd_rates()
        self.assertEqual(len(calls), 1)
        self.assertFalse(first["from_cache"])
        self.assertTrue(second["from_cache"])
        self.assertIn("Exchange Rate API", first["attribution"])

    def test_email_sends_domain_only(self):
        calls = []
        with mock.patch.object(kfa.urllib.request, "urlopen",
                               fake_urlopen_factory({"disposable": False}, calls)):
            kfa.email_domain_check("someone.private@gmail.com")
        self.assertEqual(len(calls), 1)
        self.assertIn("gmail.com", calls[0])
        self.assertNotIn("someone.private", calls[0])

    def test_frankfurter_missing_symbol_raises(self):
        calls = []
        with mock.patch.object(kfa.urllib.request, "urlopen",
                               fake_urlopen_factory({"rates": {"USD": 1.1}}, calls)):
            with self.assertRaises(kfa.FreeAPIError):
                kfa.frankfurter_rate("USD", "EGP")

    def test_cheapshark_redirect_added(self):
        calls = []
        payload = [{"title": "X", "dealID": "abc/123", "salePrice": "1.00"}]
        with mock.patch.object(kfa.urllib.request, "urlopen",
                               fake_urlopen_factory(payload, calls)):
            blob = kfa.cheapshark_deals()
        self.assertTrue(blob["data"][0]["redirect_url"].startswith(
            "https://www.cheapshark.com/redirect?dealID="))


if __name__ == "__main__":
    unittest.main(verbosity=2)
