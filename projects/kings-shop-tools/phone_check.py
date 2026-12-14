#!/usr/bin/env python3
"""Validate/normalize a phone number locally before WhatsApp outreach.

Uses python-phonenumbers (Apache-2.0, github.com/daviddrysdale/python-phonenumbers),
pinned in ../venv. The number is read from argv, never stored or logged,
and output is masked. Nothing is sent anywhere.

Usage:
  venv/bin/python bin/phone_check.py 01001234567 [--region EG]
Exit 0 = valid, 1 = invalid/unparseable.
"""
import argparse
import sys

import phonenumbers
from phonenumbers import PhoneNumberFormat


def check(raw, region="EG"):
    try:
        num = phonenumbers.parse(raw, region)
    except phonenumbers.NumberParseException:
        return {"valid": False, "reason": "unparseable"}
    valid = phonenumbers.is_valid_number(num)
    e164 = phonenumbers.format_number(num, PhoneNumberFormat.E164)
    return {
        "valid": valid,
        "e164_masked": e164[:4] + "***" + e164[-2:] if len(e164) > 6 else "***",
        "country_code": num.country_code,
        "region": phonenumbers.region_code_for_number(num),
        "possible": phonenumbers.is_possible_number(num),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("number")
    ap.add_argument("--region", default="EG")
    args = ap.parse_args(argv)
    result = check(args.number, args.region)
    print(result)
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
