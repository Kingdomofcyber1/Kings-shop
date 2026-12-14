#!/usr/bin/env python3
"""Offline tests. Run: venv/bin/python -m unittest test_github_libs_tools -v"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "bin"))

import caption_lint
import phone_check
import product_fuzzy
import qr_local

SAMPLE = [
    {"id": "claude-api-100usd-30d", "name_en": "Claude API $100 30 Days",
     "name_ar": "Claude API شهر", "selling_price_egp": 190, "available": True,
     "keywords": ["claude", "api"]},
    {"id": "meshy-ai-pro-1m", "name_en": "Meshy AI Pro 1 Month",
     "name_ar": "Meshy شهر", "selling_price_egp": 270, "available": True,
     "keywords": []},
    {"id": "paused-one", "name_en": "Claude API paused", "name_ar": "",
     "selling_price_egp": 100, "available": False, "keywords": []},
]


class FuzzyTest(unittest.TestCase):
    def test_typo_search_finds_claude(self):
        hits = product_fuzzy.search("claud api", SAMPLE)
        self.assertTrue(hits)
        self.assertEqual(hits[0][0]["id"], "claude-api-100usd-30d")

    def test_paused_hidden_by_default(self):
        hits = product_fuzzy.search("claude api paused", SAMPLE)
        self.assertNotIn("paused-one", [p["id"] for p, _ in hits])


class QrTest(unittest.TestCase):
    def test_generates_png(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "qr.png")
            qr_local.make(qr_local.BOT_LINK, out)
            self.assertGreater(os.path.getsize(out), 500)

    def test_refuses_token_url(self):
        with self.assertRaises(ValueError):
            qr_local.validate("https://example.com/?token=abc")


class PhoneTest(unittest.TestCase):
    def test_egyptian_number_masked(self):
        r = phone_check.check("01001234567")
        self.assertTrue(r["valid"])
        self.assertNotIn("0012345", r["e164_masked"])

    def test_garbage_invalid(self):
        self.assertFalse(phone_check.check("123")["valid"])


class LintTest(unittest.TestCase):
    def test_clean_caption(self):
        text = ("Kings Shop: Claude API — 190 جنيه ($3.33)\n"
                "التسليم بعد تأكيد الدفع عادة خلال ساعة\n"
                "اطلب: https://t.me/kings_shop_helper_bot")
        errors, _ = caption_lint.lint(text)
        self.assertEqual(errors, [])

    def test_banned_claims(self):
        errors, _ = caption_lint.lint(
            "King's Shop Netflix تسليم فوري قرب يخلص stock: 5")
        self.assertGreaterEqual(len(errors), 4)

    def test_fx_mismatch(self):
        errors, _ = caption_lint.lint("190 EGP ($10) https://t.me/kings_shop_helper_bot")
        self.assertTrue(any("mismatch" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
