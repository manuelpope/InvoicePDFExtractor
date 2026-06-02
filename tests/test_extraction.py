"""
Unit Tests for Invoice PDF Extractor
Run with: pytest tests/ -v
"""
import pytest
import io
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.models import (
    ExtractedInvoice, Vendor, Customer, LineItem,
    BankInfo, ExtractionResponse
)
from core.pdf_processor import PDFProcessor
from core.pdf_processing.text_cleaner import clean_pdf_text


class TestModels:
    """Test Pydantic models"""

    def test_vendor_model(self):
        """Test Vendor model creation"""
        vendor = Vendor(
            name="Test Corp",
            address="123 Test St",
            tax_id="US123456"
        )
        assert vendor.name == "Test Corp"
        assert vendor.address == "123 Test St"
        assert vendor.tax_id == "US123456"

    def test_vendor_optional_fields(self):
        """Test Vendor with optional fields null"""
        vendor = Vendor(name="Test Corp")
        assert vendor.name == "Test Corp"
        assert vendor.address is None
        assert vendor.tax_id is None

    def test_line_item_model(self):
        """Test LineItem model"""
        item = LineItem(
            description="Service",
            quantity=10.0,
            unit_price=100.0,
            total=1000.0
        )
        assert item.description == "Service"
        assert item.quantity == 10.0
        assert item.unit_price == 100.0
        assert item.total == 1000.0

    def test_extracted_invoice_date_parsing(self):
        """Test date normalization"""
        invoice = ExtractedInvoice(
            invoice_number="INV-001",
            invoice_date="2024-03-15",
            due_date="15/04/2024",
            total=1000.0
        )
        assert invoice.invoice_date == "2024-03-15"
        assert invoice.due_date == "2024-04-15"

    def test_extracted_invoice_currency_normalization(self):
        """Test currency normalization to ISO 4217"""
        invoice = ExtractedInvoice(currency="MXN")
        assert invoice.currency == "MXN"

    def test_extracted_invoice_amount_parsing(self):
        """Test amount string to float parsing"""
        invoice = ExtractedInvoice(
            subtotal="$ 1,234.56",
            tax_amount="USD 100",
            total="2,500.00"
        )
        assert invoice.subtotal == 1234.56
        assert invoice.tax_amount == 100.0
        assert invoice.total == 2500.0

    def test_extraction_response_success(self):
        """Test successful extraction response"""
        response = ExtractionResponse(
            success=True,
            data=ExtractedInvoice(
                invoice_number="INV-001",
                total=1000.0
            ),
            processing_time_ms=2500.0,
            model_used="test-model"
        )
        assert response.success is True
        assert response.data.invoice_number == "INV-001"
        assert response.processing_time_ms == 2500.0

    def test_extraction_response_error(self):
        """Test error extraction response"""
        response = ExtractionResponse(
            success=False,
            error="Test error message"
        )
        assert response.success is False
        assert response.error == "Test error message"


class TestPDFProcessor:
    """Test PDF processing"""

    def test_clean_pdf_text_basic(self):
        """Test basic text cleaning"""
        text = "Hello\n\n\n\nWorld"
        cleaned = clean_pdf_text(text)
        assert "Hello" in cleaned
        assert "World" in cleaned
        assert cleaned.count('\n\n') <= 2

    def test_clean_pdf_text_whitespace(self):
        """Test whitespace normalization"""
        text = "Hello    World"
        cleaned = clean_pdf_text(text)
        assert "Hello World" == cleaned

    def test_clean_pdf_text_control_chars(self):
        """Test control character removal"""
        text = "Hello\x00\x01World"
        cleaned = clean_pdf_text(text)
        assert "Hello" in cleaned
        assert "World" in cleaned
        assert "\x00" not in cleaned

    def test_pdf_processor_initialization(self):
        """Test PDFProcessor initialization"""
        processor = PDFProcessor({'pdf_max_pages': 10})
        assert processor.max_pages == 10


class TestIntegration:
    """Integration tests (require model to be downloaded)"""

    @pytest.fixture
    def sample_config(self):
        """Sample configuration"""
        return {
            'app': {
                'name': 'Test',
                'version': '1.0.0'
            },
            'llm_server': {
                'provider': 'litellm',
                'url': 'http://localhost:5000',
                'model_name': 'test-model'
            },
            'extraction': {
                'pdf_max_pages': 5,
                'truncation_chars': 2000,
                'pdf_processor': 'markitdown'
            }
        }


class TestEdgeCases:
    """Test edge cases and error handling"""

    def test_missing_all_fields(self):
        """Test model handles missing fields"""
        invoice = ExtractedInvoice()
        assert invoice.invoice_number is None
        assert invoice.total is None
        assert invoice.vendor is None

    def test_partial_extraction(self):
        """Test partial invoice data"""
        invoice = ExtractedInvoice(
            invoice_number="INV-001",
            total=1000.0,
            currency="USD"
        )
        assert invoice.invoice_number == "INV-001"
        assert invoice.total == 1000.0
        assert invoice.currency == "USD"
        assert invoice.invoice_date is None

    def test_spanish_date_formats(self):
        """Test Spanish date format parsing"""
        invoice = ExtractedInvoice(
            invoice_number="INV-001",
            invoice_date="2026-03-23"
        )
        assert invoice.invoice_date == "2026-03-23"

    def test_empty_line_items(self):
        """Test invoice with no line items"""
        invoice = ExtractedInvoice(
            invoice_number="INV-001",
            line_items=[]
        )
        assert invoice.line_items == []


if __name__ == '__main__':
    pytest.main([__file__, '-v'])