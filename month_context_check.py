"""Read Windows NLS month forms, or check an exported standalone/date-context table."""
import argparse
import ctypes
import json
import sys
import unicodedata
from pathlib import Path

LOCALE_SMONTHNAME1 = 0x38
LOCALE_RETURN_GENITIVE_NAMES = 0x10000000


def locale_name(locale, month, genitive=False):
    if not 1 <= month <= 12:
        raise ValueError("month must be 1..12")
    if sys.platform != "win32":
        raise OSError("Windows NLS is required to obtain reference names")
    f = ctypes.WinDLL("kernel32", use_last_error=True).GetLocaleInfoEx
    f.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_wchar_p, ctypes.c_int]
    f.restype = ctypes.c_int
    kind = LOCALE_SMONTHNAME1 + month - 1
    if genitive:
        kind |= LOCALE_RETURN_GENITIVE_NAMES
    size = f(locale, kind, None, 0)
    if not size:
        raise ctypes.WinError(ctypes.get_last_error())
    buf = ctypes.create_unicode_buffer(size)
    if not f(locale, kind, buf, size):
        raise ctypes.WinError(ctypes.get_last_error())
    return buf.value


def reference(locale):
    return {"standalone": [locale_name(locale, m) for m in range(1, 13)],
            "date_context": [locale_name(locale, m, True) for m in range(1, 13)]}


def normalize(value):
    return unicodedata.normalize("NFC", value).casefold()


def validated(table):
    if not isinstance(table, dict) or set(table) != {"standalone", "date_context"}:
        raise ValueError("table must have standalone and date_context arrays")
    for values in table.values():
        if not isinstance(values, list) or len(values) != 12 or not all(isinstance(v, str) and v for v in values):
            raise ValueError("each array must contain 12 nonempty month-name strings")
    return table


def compare(observed, expected):
    observed, expected = validated(observed), validated(expected)
    findings = []
    for context in ("standalone", "date_context"):
        for month, (actual, wanted) in enumerate(zip(observed[context], expected[context]), 1):
            if normalize(actual) != normalize(wanted):
                findings.append(dict(context=context, month=month, observed=actual, expected=wanted))
    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("locale", help="explicit Windows locale, e.g. ru-RU")
    parser.add_argument("--observed", type=Path, help="optional JSON table from the application")
    args = parser.parse_args(argv)
    try:
        expected = reference(args.locale)
        if args.observed:
            findings = compare(json.loads(args.observed.read_text(encoding="utf-8-sig")), expected)
            print(json.dumps({"locale": args.locale, "mismatches": findings}, ensure_ascii=True, indent=2))
            return int(bool(findings))
        print(json.dumps(expected, ensure_ascii=True, indent=2))
        return 0
    except (OSError, ValueError) as exc:
        parser.exit(2, f"input/reference error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
