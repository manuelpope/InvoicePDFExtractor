# Invoice PDF Extractor - SPEC.md

## Concept & Vision

A robust, language-agnostic invoice extraction system that processes PDF invoices from any country/language and returns standardized JSON with English field names. Built with performance-first local LLM inference using llama.cpp, ensuring privacy, speed, and zero API costs.

**Core Philosophy**: "Extract once, understand everywhere" - Normalize any invoice format to a universal English JSON schema.

## Technical Architecture

### Stack
- **Runtime**: Python 3.10+
- **LLM Engine**: llama-cpp-python (llama.cpp binding)
- **Model**: gemma-4-E4B-it-uncensored-heretic-Q4_K_M.gguf (quantized)
- **PDF Parsing**: pdfplumber (layout-preserving) or PyMuPDF
- **API Framework**: Flask (lightweight, production-ready)
- **JSON Validation**: Pydantic

### Project Structure
```
invoice-extractor/
├── app.py                 # Flask API entry point
├── extractor.py           # Core extraction logic
├── pdf_processor.py       # PDF text extraction
├── llm_service.py         # llama.cpp wrapper
├── models.py              # Pydantic schemas
├── prompts.py             # System prompts for extraction
├── config.py              # Configuration
├── requirements.txt
├── models/                # GGUF models (gitignored)
│   └── .gitkeep
├── tests/
│   ├── test_extraction.py
│   └── sample_invoices/
└── README.md
```

## Functionality Specification

### Core Features

#### 1. PDF Text Extraction
- Extract text from PDF invoices preserving layout
- Handle multi-page invoices
- Support scanned PDFs (OCR optional, not implemented v1)
- Clean and normalize extracted text

#### 2. LLM-Powered Extraction
- Use GGUF model with llama.cpp for local inference
- Structured JSON output with Pydantic validation
- Language-agnostic: Works with Spanish, English, French, German, etc.
- Consistent field naming regardless of source language

#### 3. Standardized JSON Schema
All extracted invoices normalize to this English schema:

```json
{
  "invoice_number": "string",
  "invoice_date": "YYYY-MM-DD",
  "due_date": "YYYY-MM-DD | null",
  "vendor": {
    "name": "string",
    "address": "string | null",
    "tax_id": "string | null",
    "email": "string | null"
  },
  "customer": {
    "name": "string",
    "address": "string | null",
    "tax_id": "string | null",
    "email": "string | null"
  },
  "line_items": [
    {
      "description": "string",
      "quantity": "float",
      "unit_price": "float",
      "total": "float",
      "unit": "string | null"
    }
  ],
  "subtotal": "float",
  "tax_rate": "float | null",
  "tax_amount": "float | null",
  "discount": "float | null",
  "total": "float",
  "currency": "string (ISO 4217)",
  "payment_terms": "string | null",
  "bank_info": {
    "bank_name": "string | null",
    "account_number": "string | null",
    "routing_number": "string | null",
    "iban": "string | null"
  },
  "notes": "string | null",
  "raw_text_preview": "string (first 500 chars)"
}
```

#### 4. REST API Endpoints

**POST /extract**
- Input: PDF file (multipart/form-data)
- Output: JSON with extracted fields
- Headers: `Content-Type: multipart/form-data`
- Returns: Standardized JSON or error

**POST /extract-batch**
- Input: Array of PDF files
- Output: Array of JSON extractions
- Limit: 10 files per batch

**GET /health**
- Returns service health status
- Checks: model loaded, memory available

**GET /model-info**
- Returns: model name, quantization, context size

### User Interactions

1. **Upload & Extract Flow**
   - User uploads PDF via POST /extract
   - Server validates PDF format
   - PDF text extracted
   - LLM processes text → structured JSON
   - Response returned with confidence indicators

2. **Error Handling**
   - Invalid PDF: 400 Bad Request
   - PDF unreadable: 422 Unprocessable Entity
   - Model not loaded: 503 Service Unavailable
   - Extraction failed: 500 with error details

### Edge Cases

1. **Multi-language invoices**: Prompt designed to extract from any language
2. **Missing fields**: Use `null` for absent fields, don't hallucinate
3. **Complex layouts**: Prompt includes table parsing guidance
4. **Very long invoices**: Truncate to 4000 tokens for LLM
5. **Handwritten elements**: Best effort, flag as uncertain
6. **Currency symbols**: Normalize to ISO 4217 codes

## Prompt Engineering

### System Prompt Strategy
```
You are an expert invoice data extraction system. Extract structured data from any invoice regardless of language.

OUTPUT FORMAT: Valid JSON matching the exact schema provided.
RULES:
- Return ONLY JSON, no explanations
- Use null for missing fields
- Dates in YYYY-MM-DD format
- Currency codes in ISO 4217 (USD, EUR, MXN, etc.)
- Numbers as floats, no currency symbols
- Line items as array, most recent first
- If unsure, use null
```

### Few-shot Examples
Include 2-3 examples of invoices in different languages to improve extraction consistency.

## Performance Targets

- **PDF parsing**: < 1 second for 10-page invoice
- **LLM inference**: < 5 seconds on CPU, < 1 second on GPU
- **Total end-to-end**: < 10 seconds per invoice
- **Memory usage**: < 8GB RAM for model + app

## Configuration

### Environment Variables
```
MODEL_PATH=models/gemma-4-E4B-it-uncensored-heretic-Q4_K_M.gguf
N_GPU_LAYERS=0  # 0 for CPU, -1 for all, N for N layers
CONTEXT_SIZE=4096
MAX_TOKENS=2048
THREADS=4  # CPU threads for inference
```

## Testing Strategy

### Unit Tests
- PDF text extraction accuracy
- JSON schema validation
- Date parsing edge cases
- Currency normalization

### Integration Tests
- Full extraction pipeline with sample invoices
- Multi-language invoice handling
- Batch processing

### Sample Invoices
Include 3-5 sample invoices in different languages for testing:
- Spanish (Mexico/Latin America)
- English (US format)
- German (European format)
