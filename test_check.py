import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from month_context_check import compare, reference, locale_name, main


def synthetic():
    return {"standalone": [f"Month-{m}" for m in range(1,13)],
            "date_context": [f"Date-{m}" for m in range(1,13)]}


class CompareTests(unittest.TestCase):
    def test_same(self): self.assertEqual(compare(synthetic(), synthetic()), [])
    def test_context_only(self):
        ref=synthetic(); got=synthetic(); got['date_context']=got['standalone'][:]
        findings=compare(got,ref)
        self.assertEqual(len(findings),12)
        self.assertEqual({f['context'] for f in findings},{'date_context'})
    def test_standalone_only(self):
        ref=synthetic(); got=synthetic(); got['standalone']=got['date_context'][:]
        self.assertEqual({f['context'] for f in compare(got,ref)},{'standalone'})
    def test_case(self):
        ref=synthetic(); got={k:[v.upper() for v in arr] for k,arr in ref.items()}
        self.assertEqual(compare(got,ref),[])
    def test_unicode_nfc(self):
        ref=synthetic(); got=synthetic(); ref['standalone'][0]='février'; got['standalone'][0]='fe\u0301vrier'
        self.assertEqual(compare(got,ref),[])
    def test_wrong_shape(self):
        for table in (None,[],{},dict(standalone=[]),dict(standalone=['x']*12,date_context=['y']*11)):
            with self.subTest(table=table),self.assertRaises(ValueError): compare(table,synthetic())
    def test_empty_value(self):
        got=synthetic(); got['date_context'][0]=''
        with self.assertRaises(ValueError): compare(got,synthetic())
    def test_nonstring(self):
        got=synthetic(); got['standalone'][0]=1
        with self.assertRaises(ValueError): compare(got,synthetic())
    def test_month_bounds(self):
        for month in (0,13):
            with self.assertRaises(ValueError): locale_name('en-US',month)
    def test_cli_reference(self):
        with patch('month_context_check.reference', return_value=synthetic()),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(['en-US']),0); self.assertEqual(json.loads(out.getvalue()),synthetic())
    def test_cli_regression(self):
        with tempfile.TemporaryDirectory() as d, patch('month_context_check.reference',return_value=synthetic()), contextlib.redirect_stdout(io.StringIO()):
            got=synthetic(); got['date_context']=got['standalone'][:]; p=Path(d)/'got.json'; p.write_text(json.dumps(got))
            self.assertEqual(main(['en-US','--observed',str(p)]),1)
    def test_cli_bad(self):
        with tempfile.TemporaryDirectory() as d,patch('month_context_check.reference',return_value=synthetic()),contextlib.redirect_stderr(io.StringIO()):
            p=Path(d)/'bad.json'; p.write_text('broken')
            with self.assertRaises(SystemExit) as e: main(['en-US','--observed',str(p)])
            self.assertEqual(e.exception.code,2)


@unittest.skipUnless(sys.platform=='win32','requires Windows NLS')
class WindowsTests(unittest.TestCase):
    def test_russian(self):
        ref=reference('ru-RU')
        self.assertEqual(ref['standalone'][11].casefold(),'декабрь')
        self.assertEqual(ref['date_context'][11].casefold(),'декабря')
        self.assertEqual(len(compare(dict(standalone=ref['standalone'],date_context=ref['standalone']),ref)),12)
    def test_english_control(self):
        ref=reference('en-US')
        self.assertEqual(compare(dict(standalone=ref['standalone'],date_context=ref['standalone']),ref),[])
    def test_invalid_locale(self):
        with self.assertRaises(OSError): reference('invalid-locale-zzzz')

if __name__=='__main__': unittest.main()
