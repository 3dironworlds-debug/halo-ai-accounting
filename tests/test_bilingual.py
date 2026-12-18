import ast
import json
from pathlib import Path
import re
import subprocess
import sys
import os
import pytest
from app import i18n
from app.db import initialize_database, connect
from app.core.security import ensure_user_passwords, authenticate_user
from app.accounting.journal import JournalInput, JournalLineInput, create_journal, trial_balance
from app.accounting.invoices import InvoiceInput, InvoiceLineInput, create_purchase_invoice, get_invoice_details
from app.core.maintenance import create_invoice_print_html
from app.accounting.pos import create_pos_receipt_html

ROOT = Path(__file__).resolve().parents[1]

def test_catalog_covers_all_literal_translation_calls():
    catalog = i18n.CATALOG
    assert len(catalog) >= 1000
    for p in (ROOT / 'app').rglob('*.py'):
        for n in ast.walk(ast.parse(p.read_text(encoding='utf8'))):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'tr' and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
                assert n.args[0].value in catalog, (p,n.args[0].value)

@pytest.mark.parametrize('language,expected',[('fa','داشبورد'),('en','Dashboard')])
def test_language_in_fresh_process(language, expected):
    p = subprocess.run([sys.executable, '-c', 'from app.i18n import tr; print(tr("داشبورد"))', '--lang',language],cwd=ROOT, env={**os.environ,'PYTHONIOENCODING':'utf-8'},capture_output=True,text=True,encoding='utf8',check=True)
    assert p.stdout.strip() == expected

def test_preference_saved_without_changing_active_session(monkeypatch,tmp_path):
    monkeypatch.setattr(i18n,'LANG_PATH',tmp_path/'language.json')
    active=i18n.get_language()
    i18n.save_language('en')
    assert i18n.preferred_language()=='en' and i18n.get_language()==active
    i18n.save_language('fa')
    assert i18n.preferred_language()=='fa'
    with pytest.raises(ValueError): i18n.save_language('xx')

def test_multiline_validation_translation(monkeypatch):
    monkeypatch.setattr(i18n,'_ACTIVE_LANGUAGE','en')
    msg=i18n.tr_message('ردیف 2: تعداد باید بزرگ‌تر از صفر باشد.\nجمع بدهکار و بستانکار برابر نیست. بدهکار=100 بستانکار=50')
    assert 'Row 2:' in msg and 'Quantity must be greater than zero.' in msg and 'Debit=100 credit=50' in msg

def test_bilingual_print_and_financial_data(monkeypatch):
    initialize_database()
    ensure_user_passwords()
    authenticate_user('admin','admin123')
    # A real write + journal + audit + receipt through the original accounting engine.
    conn=connect()
    try:
        vendor=conn.execute("SELECT id FROM parties WHERE code='VEND-001'").fetchone()[0]
        product=conn.execute("SELECT id FROM products WHERE code='P-001'").fetchone()[0]
        warehouse=conn.execute("SELECT id FROM warehouses WHERE code='MAIN'").fetchone()[0]
    finally: conn.close()
    invoice_id=create_purchase_invoice(InvoiceInput('1405/01/01',vendor,warehouse,'<script>unsafe</script>',[InvoiceLineInput(product,'test',2,100,10)]))
    original=get_invoice_details(invoice_id)
    assert original['header']['total_net']==190
    assert original['header']['journal_header_id']
    before=trial_balance()
    for lang,attr,label in [('fa','lang="fa" dir="rtl"','فاکتور خرید'),('en','lang="en" dir="ltr"','Purchase invoice')]:
        monkeypatch.setattr(i18n,'_ACTIVE_LANGUAGE',lang)
        html=create_invoice_print_html(invoice_id).read_text(encoding='utf8')
        assert attr in html and label in html and '190.00' in html
        assert '&lt;script&gt;unsafe&lt;/script&gt;' in html
        receipt=create_pos_receipt_html(invoice_id,200).read_text(encoding='utf8')
        assert attr in receipt and '190.00' in receipt
        assert get_invoice_details(invoice_id)==original
        assert trial_balance()==before
    conn=connect()
    try: assert conn.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    finally: conn.close()
