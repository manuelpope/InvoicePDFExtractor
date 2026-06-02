"""
Core Data Models - Shared Pydantic and dataclass models
"""
from dataclasses import dataclass, field
from datetime import date
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, Field, field_validator
import re


@dataclass
class PDFPage:
    """Represents a single page of extracted text"""
    page_number: int
    text: str
    tables: List[List[List[str]]] = field(default_factory=list)


@dataclass
class ExtractedPDF:
    """Complete PDF extraction result"""
    total_pages: int
    pages: List[PDFPage]
    full_text: str
    text_length: int
    tables: List[List[List[str]]] = field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = None

    def __post_init__(self):
        if self.pages is None:
            self.pages = []
        if self.tables is None:
            self.tables = []


@dataclass
class LLMGenerationResult:
    """Result from LLM generation call"""
    text: str
    duration_ms: float
    tokens_generated: int
    finish_reason: str = "stop"
    parsed_object: Optional[Any] = None


class Vendor(BaseModel):
    """Invoice vendor/supplier information"""
    name: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    email: Optional[str] = None


class Customer(BaseModel):
    """Invoice customer/billing information"""
    name: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    email: Optional[str] = None


class LineItem(BaseModel):
    """Individual invoice line item"""
    description: Optional[str] = None
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    total: Optional[float] = None
    unit: Optional[str] = None


class BankInfo(BaseModel):
    """Bank/payment information"""
    bank_name: Optional[str] = None
    account_number: Optional[str] = None
    routing_number: Optional[str] = None
    iban: Optional[str] = None


class ExtractedInvoice(BaseModel):
    """Complete extracted invoice data structure"""
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    due_date: Optional[str] = None
    vendor: Optional[Vendor] = None
    customer: Optional[Customer] = None
    line_items: List[LineItem] = Field(default_factory=list)
    subtotal: Optional[float] = None
    tax_rate: Optional[float] = None
    tax_amount: Optional[float] = None
    discount: Optional[float] = None
    total: Optional[float] = None
    currency: Optional[str] = "USD"
    payment_terms: Optional[str] = None
    bank_info: Optional[BankInfo] = None
    notes: Optional[str] = None
    raw_text_preview: Optional[str] = None

    @field_validator('invoice_date', 'due_date', mode='before')
    @classmethod
    def parse_date(cls, v):
        """Normalize dates to YYYY-MM-DD format"""
        if v is None:
            return None
        if isinstance(v, date):
            return v.isoformat()
        if isinstance(v, str):
            formats = [
                '%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%d-%m-%Y',
                '%Y/%m/%d', '%d.%m.%Y', '%Y-%m-%dT%H:%M:%S'
            ]
            for fmt in formats:
                try:
                    from datetime import datetime
                    parsed = datetime.strptime(v.strip(), fmt)
                    return parsed.date().isoformat()
                except ValueError:
                    continue
            return v.strip()
        return str(v)

    @field_validator('currency', mode='before')
    @classmethod
    def normalize_currency(cls, v):
        """Normalize currency to ISO 4217"""
        if v is None:
            return "USD"
        symbol_map = {
            '$': 'USD', '€': 'EUR', '£': 'GBP', '¥': 'JPY',
            'MXN': 'MXN', 'ARS': 'ARS', 'BRL': 'BRL', 'COP': 'COP',
            'CLP': 'CLP', 'PEN': 'PEN'
        }
        v_upper = str(v).upper().strip()
        if v_upper in symbol_map.values():
            return v_upper
        if v in symbol_map:
            return symbol_map[v]
        return v_upper[:3]

    @field_validator('subtotal', 'tax_amount', 'discount', 'total', mode='before')
    @classmethod
    def parse_amount(cls, v):
        """Parse amount strings to float"""
        if v is None:
            return None
        if isinstance(v, (int, float)):
            return float(v)
        cleaned = re.sub(r'[^\d.\-]', '', str(v))
        try:
            return float(cleaned) if cleaned else None
        except ValueError:
            return None

    model_config = {
        "json_schema_extra": {
            "example": {
                "invoice_number": "INV-2024-001234",
                "invoice_date": "2024-03-15",
                "due_date": "2024-04-15",
                "vendor": {"name": "Acme Corp", "address": "123 Business St", "tax_id": "US123456789"},
                "customer": {"name": "Client Inc", "address": "456 Client Ave"},
                "line_items": [{"description": "Services", "quantity": 10.0, "unit_price": 150.0, "total": 1500.0}],
                "subtotal": 1500.0, "tax_rate": 10.0, "tax_amount": 150.0, "total": 1650.0, "currency": "USD"
            }
        }
    }


class ExtractionResponse(BaseModel):
    """API response wrapper"""
    success: bool = True
    data: Optional[ExtractedInvoice] = None
    error: Optional[str] = None
    processing_time_ms: Optional[float] = None
    model_used: Optional[str] = None


class BatchExtractionResponse(BaseModel):
    """Batch API response"""
    success: bool = True
    results: List[ExtractionResponse] = Field(default_factory=list)
    total_processed: int = 0
    total_time_ms: float = 0


class ExtractionProcessResponse(BaseModel):
    """Extraction process record for CRUD"""
    id: str
    created_at: str
    status: str
    filename: str
    invoice_number: Optional[str] = None
    confidence_score: Optional[float] = None
    processing_time_ms: Optional[float] = None
    error_message: Optional[str] = None


class ExtractionDetailResponse(BaseModel):
    """Detailed extraction response including full invoice data"""
    id: str
    created_at: str
    status: str
    filename: str
    confidence_score: Optional[float] = None
    processing_time_ms: Optional[float] = None
    data: Optional[ExtractedInvoice] = None
    error_message: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    llm_available: bool
    model_name: str
    extractions_count: int
    version: str = "1.0.0"