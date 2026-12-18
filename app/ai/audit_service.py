from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction
import json
from app.ai.local_ai_client import LocalAIClient, AIResult
from app.accounting.journal import get_journal_details
from app.accounting.invoices import get_invoice_details
from app.accounting.cashbank import get_rp_details
from app.accounting.checks import get_check_details
from app.db import connect

BASE_RULES = tr('\nYou are a strict internal-control assistant for an Iranian-style accounting desktop app.\nYou must not create, modify, approve, or post records.\nYou only analyze the provided accounting record and return practical warnings.\nRespond in Persian.\nBe concise and professional.\nNever invent tax/legal rules.\nNever say the record is legally compliant. Say only "از نظر کنترل\u200cهای داخلی نرم\u200cافزار".\n')

def save_ai_log(entity_type: str, entity_id: int, result: AIResult) -> None:
    conn = connect()
    try:
        conn.execute("""
            INSERT INTO ai_audit_logs(entity_type, entity_id, severity, title, message, raw_response)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (entity_type, entity_id, "info" if result.ok else "warning",
              "AI Audit Result" if result.ok else "AI Offline/Error", result.text, result.raw))
        conn.commit()
    finally:
        conn.close()

def audit_journal_with_ai(header_id: int) -> AIResult:
    details = get_journal_details(header_id)
    prompt = tr('این سند حسابداری را بررسی کن: بدهکار/بستانکار، حساب مشکوک، شرح ضعیف، طرف حساب، مبلغ غیرعادی.\n\n') + json.dumps(details, ensure_ascii=False, indent=2)
    result = LocalAIClient().ask(BASE_RULES, prompt)
    save_ai_log("journal", header_id, result)
    return result

def audit_invoice_with_ai(invoice_id: int) -> AIResult:
    details = get_invoice_details(invoice_id)
    prompt = tr('این فاکتور را بررسی کن: شخص، کالا، تخفیف، تعداد، قیمت، انبار، سند لینک\u200cشده و کنترل\u200cهای داخلی.\n\n') + json.dumps(details, ensure_ascii=False, indent=2)
    result = LocalAIClient().ask(BASE_RULES, prompt)
    save_ai_log(details["header"].get("invoice_type", "invoice"), invoice_id, result)
    return result

def audit_rp_with_ai(rp_id: int) -> AIResult:
    details = get_rp_details(rp_id)
    prompt = tr('این دریافت/پرداخت را بررسی کن: نوع عملیات، شخص، صندوق/بانک، حساب هزینه، مبلغ، شرح و سند لینک\u200cشده.\n\n') + json.dumps(details, ensure_ascii=False, indent=2)
    result = LocalAIClient().ask(BASE_RULES, prompt)
    save_ai_log("receipt_payment", rp_id, result)
    return result


def audit_check_with_ai(check_id: int) -> AIResult:
    details = get_check_details(check_id)
    prompt = (
        tr('این چک را بررسی کن: نوع چک، شماره، تاریخ صدور/دریافت، سررسید، طرف حساب، مبلغ، وضعیت، صندوق/بانک و ریسک\u200cهای کنترل داخلی.\n\n')
        + json.dumps(details, ensure_ascii=False, indent=2)
    )
    result = LocalAIClient().ask(BASE_RULES, prompt)
    save_ai_log("check", check_id, result)
    return result
