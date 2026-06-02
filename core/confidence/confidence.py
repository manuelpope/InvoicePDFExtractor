"""
Confidence Calculator - Calculate confidence scores for extracted invoices
"""
from typing import Optional
from core.models import ExtractedInvoice

VALID_CURRENCIES = {'USD', 'EUR', 'GBP', 'JPY', 'MXN', 'ARS', 'BRL', 'COP', 'CLP', 'PEN'}

MINIMUM_REQUIRED_FIELDS = 3
HIGH_VALUE_THRESHOLD = 1000000


def calculate_confidence(invoice: ExtractedInvoice) -> float:
    """
    Calculate confidence score for an extracted invoice.

    Score is based on:
    - Completeness (fields present)
    - Data quality (valid values, reasonable ranges)
    - Consistency (relationships between fields)

    Args:
        invoice: ExtractedInvoice instance

    Returns:
        Confidence score between 0.0 and 1.0
    """
    score = 0.0
    max_score = 0.0

    score, max_score = _score_completeness(invoice, score, max_score)
    score, max_score = _score_vendor_customer(invoice, score, max_score)
    score, max_score = _score_financials(invoice, score, max_score)
    score, max_score = _score_line_items(invoice, score, max_score)

    if max_score == 0:
        return 0.0

    return min(score / max_score, 1.0)


def _score_completeness(invoice: ExtractedInvoice, score: float, max_score: float) -> tuple[float, float]:
    """Score based on field completeness"""
    max_score += 10
    fields = [
        invoice.invoice_number is not None,
        invoice.invoice_date is not None,
        invoice.vendor is not None and invoice.vendor.name is not None,
        invoice.customer is not None and invoice.customer.name is not None,
        invoice.total is not None,
        invoice.currency is not None,
        invoice.line_items is not None and len(invoice.line_items) > 0,
    ]
    score += sum(fields)
    return score, max_score


def _score_vendor_customer(invoice: ExtractedInvoice, score: float, max_score: float) -> tuple[float, float]:
    """Score based on vendor/customer info"""
    max_score += 5
    if invoice.vendor:
        if invoice.vendor.name:
            score += 1.5
        if invoice.vendor.tax_id:
            score += 1.0
        if invoice.vendor.address:
            score += 0.5

    if invoice.customer:
        if invoice.customer.name:
            score += 1.5
        if invoice.customer.tax_id:
            score += 0.5
    return score, max_score


def _score_financials(invoice: ExtractedInvoice, score: float, max_score: float) -> tuple[float, float]:
    """Score based on financial data quality"""
    max_score += 10

    if invoice.currency and invoice.currency.upper() in VALID_CURRENCIES:
        score += 1.0

    if invoice.subtotal is not None and invoice.subtotal >= 0:
        score += 1.5

    if invoice.tax_amount is not None and invoice.tax_amount >= 0:
        score += 1.5

    if invoice.total is not None and invoice.total >= 0:
        score += 2.0

        if invoice.subtotal is not None and invoice.tax_amount is not None:
            expected_total = invoice.subtotal + invoice.tax_amount
            if abs(invoice.total - expected_total) < 0.01:
                score += 2.0
            elif abs(invoice.total - expected_total) < abs(expected_total * 0.1):
                score += 1.0

    if invoice.discount is not None:
        if invoice.discount >= 0:
            score += 0.5

    return score, max_score


def _score_line_items(invoice: ExtractedInvoice, score: float, max_score: float) -> tuple[float, float]:
    """Score based on line items"""
    max_score += 5

    if not invoice.line_items or len(invoice.line_items) == 0:
        return score, max_score

    valid_items = 0
    for item in invoice.line_items:
        if item.description and item.total is not None:
            valid_items += 1
            if item.quantity is not None and item.quantity > 0:
                valid_items += 0.5
            if item.unit_price is not None and item.unit_price > 0:
                valid_items += 0.5

    score += min(valid_items / len(invoice.line_items), 1.0) * 3

    total_from_items = sum(item.total for item in invoice.line_items if item.total is not None)
    if total_from_items > 0 and invoice.subtotal is not None:
        if abs(total_from_items - invoice.subtotal) < 0.01:
            score += 2.0
        elif abs(total_from_items - invoice.subtotal) < abs(invoice.subtotal * 0.1):
            score += 1.0

    return score, max_score


def get_confidence_level(confidence: float) -> str:
    """Get human-readable confidence level"""
    if confidence >= 0.9:
        return "very_high"
    elif confidence >= 0.7:
        return "high"
    elif confidence >= 0.5:
        return "medium"
    elif confidence >= 0.3:
        return "low"
    return "very_low"