# Invoice PDF Extractor - Class Model Documentation

## Overview

This document describes the class architecture of the Invoice PDF Extractor system, showing the relationships between components and their responsibilities.

---

## Architecture Summary

```
Flask API (app.py)
    │
    ├── ExtractionService (services/extraction.py)
    │       │
    │       ├── PDFProcessor (pdf_processor.py)
    │       │       └── ExtractedPDF, PDFPage (dataclasses)
    │       │
    │       └── LLM Client (llm_client/)
    │               │
    │               ├── LLMClientInterface (ABC) - base.py
    │               ├── OllamaClient - ollama_client.py (httpx)
    │               ├── OllamaNativeClient - ollama_native_client.py (ollama SDK)
    │               └── OpenAICompatibleClient - httpx_client.py (OpenAI SDK)
    │
    ├── MemoryStore (crud/memory_store.py)
    │       └── ExtractionProcess (dataclass)
    │
    └── Models (models.py)
            ├── ExtractedInvoice (Pydantic BaseModel)
            ├── Vendor, Customer, LineItem, BankInfo (Pydantic)
            └── ExtractionResponse, HealthResponse, etc.
```

---

## Class Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Flask Application                               │
│                            (app.py - create_app())                          │
├─────────────────────────────────────────────────────────────────────────────┤
│ Responsibilities:                                                              │
│   - Initialize Flask app with configuration                                   │
│   - Register API routes                                                       │
│   - Manage service lifecycle                                                 │
│   - Handle CORS and error responses                                           │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       │ creates
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         ExtractionService                                    │
│                      (services/extraction.py)                               │
├─────────────────────────────────────────────────────────────────────────────┤
│ Attributes:                                                                   │
│   - config: dict                                                            │
│   - pdf_processor: PDFProcessor                                              │
│   - llm_client: LLMClientInterface                                         │
│   - truncation_chars: int                                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│ Methods:                                                                      │
│   + extract_from_file(pdf_path: str) -> tuple[ExtractedInvoice, float, str]│
│   + extract_from_bytes(pdf_bytes: bytes) -> tuple[ExtractedInvoice, float, str]
│   + _run_extraction(pdf_extractor) -> tuple                                 │
│   + _call_llm_with_schema(raw_text) -> LLMGenerationResult (structured)     │
│   + _call_llm(raw_text) -> LLMGenerationResult (manual fallback)            │
│   + health_check() -> bool                                                  │
└─────────────────────────────────────────────────────────────────────────────┘
                     │                           │
                     │ uses                       │ injected
                     ▼                           ▼
┌─────────────────────────────┐   ┌───────────────────────────────────────┐
│        PDFProcessor          │   │        LLMClientInterface (ABC)        │
│       (pdf_processor.py)    │   │              (base.py)                  │
├─────────────────────────────┤   ├───────────────────────────────────────┤
│ Attributes:                 │   │ Methods:                               │
│   - config: dict            │   │   + generate(...) -> LLMGenerationResult
│   - max_pages: int          │   │   + generate_with_schema(...) -> LLMGenerationResult
│   - _pdfplumber: Module     │   │   + extract_json(text) -> dict         │
│   - _pymupdf: Module        │   │   + health_check() -> bool            │
├─────────────────────────────┤   │   + get_model_name() -> str            │
│ Methods:                   │   └───────────────────────────────────────┘
│   + extract(pdf_path)       │               │
│   + extract_bytes(bytes)    │               │ implements
│   + _extract_with_backend() │               ▼
│   + _build_extracted_pdf()  │   ┌───────────────────────────────────────┐
└─────────────────────────────┘   │        LLM Client Implementations       │
                     │            │              (llm_client/)               │
                     │            ├───────────────────────────────────────┤
                     │            │                                       │
                     ▼            ▼                                       ▼
     ┌───────────────────────────┐  ┌─────────────────┐  ┌─────────────────┐
     │     ExtractedPDF            │  │  OllamaClient   │  │ OllamaNative    │
     │       (dataclass)          │  │  (ollama_client) │  │ (ollama_native) │
     ├───────────────────────────┤  ├─────────────────┤  ├─────────────────┤
     │ Attributes:                │  │ Uses: httpx     │  │ Uses: ollama SDK│
     │   - total_pages: int     │  │                 │  │                 │
     │   - pages: List[PDFPage] │  │ Structured: NO   │  │ Structured: YES │
     │   - full_text: str       │  │ (manual parse)  │  │ (format=schema) │
     │   - text_length: int     │  │                 │  │                 │
     │   - metadata: dict       │  └─────────────────┘  └─────────────────┘
     └───────────────────────────┘
                     │
                     │ contains
                     ▼
     ┌───────────────────────────┐
     │        PDFPage            │
     ├───────────────────────────┤
     │ Attributes:               │
     │   - page_number: int     │
     │   - text: str             │
     │   - tables: List          │
     └───────────────────────────┘

     ┌───────────────────────────────────────────────────────────────────────────┐
     │                       LLMGenerationResult (dataclass)                   │
     ├───────────────────────────────────────────────────────────────────────────┤
     │ Attributes:                                                               │
     │   - text: str                                                            │
     │   - duration_ms: float                                                   │
     │   - tokens_generated: int                                                 │
     │   - finish_reason: str                                                   │
     │   - parsed_object: Any (for structured output)                          │
     └───────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                              Data Models (models.py)                       │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐      │
│  │   Vendor    │  │  Customer   │  │  LineItem   │  │  BankInfo   │      │
│  ├─────────────┤  ├─────────────┤  ├─────────────┤  ├─────────────┤      │
│  │ name        │  │ name        │  │ description│  │ bank_name  │      │
│  │ address     │  │ address     │  │ quantity   │  │ account_no │      │
│  │ tax_id      │  │ tax_id      │  │ unit_price│  │ routing_no │      │
│  │ email       │  │ email       │  │ total     │  │ iban       │      │
│  └─────────────┘  └─────────────┘  │ unit      │  └─────────────┘      │
│                                     └─────────────┘                         │
│                                                                             │
│                    ┌──────────────────────────────────────┐               │
│                    │    ExtractedInvoice (Pydantic BaseModel) │            │
│                    ├─────────────────────────────────────────────────────────┤
│                    │ Attributes:                                             │
│                    │   - invoice_number: str | None                         │
│                    │   - invoice_date: str | None                          │
│                    │   - due_date: str | None                              │
│                    │   - vendor: Vendor | None                             │
│                    │   - customer: Customer | None                          │
│                    │   - line_items: List[LineItem]                        │
│                    │   - subtotal: float | None                          │
│                    │   - tax_rate: float | None                           │
│                    │   - tax_amount: float | None                         │
│                    │   - discount: float | None                            │
│                    │   - total: float | None                              │
│                    │   - currency: str (ISO 4217)                           │
│                    │   - payment_terms: str | None                         │
│                    │   - bank_info: BankInfo | None                       │
│                    │   - notes: str | None                                 │
│                    │   - raw_text_preview: str | None                       │
│                    ├─────────────────────────────────────────────────────────┤
│                    │ Validators:                                            │
│                    │   + parse_date() - normalize to YYYY-MM-DD             │
│                    │   + normalize_currency() - to ISO 4217                 │
│                    │   + parse_amount() - strings to float                 │
│                    └─────────────────────────────────────────────────────────┘
│                                                                             │
│                    ┌──────────────────────────────────────┐               │
│                    │       ExtractionResponse (Pydantic)    │               │
│                    ├──────────────────────────────────────┤               │
│                    │   - success: bool                        │               │
│                    │   - data: ExtractedInvoice | None     │               │
│                    │   - error: str | None                   │               │
│                    │   - processing_time_ms: float | None    │               │
│                    │   - model_used: str | None             │               │
│                    └──────────────────────────────────────┘               │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                           CRUD Layer (crud/)                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────┐                                   │
│  │           MemoryStore               │                                   │
│  ├─────────────────────────────────────┤                                   │
│  │ Methods:                            │                                   │
│  │   + create(...) -> ExtractionProcess │                                   │
│  │   + get(id) -> ExtractionProcess    │                                   │
│  │   + list_all() -> List[Extraction] │                                   │
│  │   + list_by_status(status) -> List │                                   │
│  │   + update(id, ...) -> Extraction  │                                   │
│  │   + delete(id) -> bool              │                                   │
│  │   + count() -> int                  │                                   │
│  └─────────────────────────────────────┘                                   │
│                                                                             │
│  ┌─────────────────────────────────────┐                                   │
│  │       ExtractionProcess (dataclass)  │                                   │
│  ├─────────────────────────────────────┤                                   │
│  │ Attributes:                          │                                   │
│  │   - id: str                         │                                   │
│  │   - created_at: datetime             │                                   │
│  │   - status: str (pending/success/failed)
│  │   - filename: str                    │                                   │
│  │   - invoice_number: str | None      │                                   │
│  │   - confidence_score: float | None │                                   │
│  │   - processing_time_ms: float | None│                                   │
│  │   - extraction_data: dict | None   │                                   │
│  │   - error_message: str | None      │                                   │
│  └─────────────────────────────────────┘                                   │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Component Descriptions

### 1. Flask Application (`app.py`)

**Type**: Flask Application Factory

**Purpose**: Entry point for the REST API

**Key Responsibilities**:
- Load configuration from YAML
- Create and configure Flask app
- Register API routes
- Enable CORS
- Handle file uploads and error responses

**Routes**:
| Route | Method | Description |
|-------|--------|-------------|
| `/health` | GET | Health check |
| `/extract` | POST | Extract single invoice |
| `/extract-batch` | POST | Batch extract multiple PDFs |
| `/extractions` | GET | List all extractions |
| `/extractions/<id>` | GET | Get extraction by ID |
| `/extractions/<id>` | DELETE | Delete extraction |

---

### 2. ExtractionService (`services/extraction.py`)

**Type**: Service Class

**Purpose**: Orchestrate the extraction pipeline

**Key Responsibilities**:
- Coordinate PDF processing and LLM extraction
- Handle file and bytes input
- Try structured output first, fallback to manual extraction
- Calculate confidence scores

**Pipeline**:
```
PDF Input → PDFProcessor → ExtractedPDF → LLMClient → LLMGenerationResult
                                                    │
                                                    ├── parsed_object (structured output)
                                                    │
                                                    └── text → extract_json() → dict
                                                    │
                                                    ▼
                                            ExtractedInvoice (Pydantic validation)
```

**Structured Output Strategy**:
1. Try `generate_with_schema()` with Pydantic model - automatic validation
2. If fails, fallback to `generate()` + manual `extract_json()`

---

### 3. LLM Client Interface (`llm_client/base.py`)

**Type**: Abstract Base Class

**Purpose**: Define contract for LLM clients

**Methods**:
```python
@abstractmethod
def generate(prompt, system_prompt=None, max_tokens=2048, temperature=0.1, stop=None) -> LLMGenerationResult

@abstractmethod
def generate_with_schema(prompt, response_model, system_prompt=None, max_tokens=4096, temperature=0) -> LLMGenerationResult

@abstractmethod
def extract_json(text) -> Optional[Dict[str, Any]]

@abstractmethod
def health_check() -> bool

def get_model_name() -> str
```

---

### 4. LLM Client Implementations (`llm_client/`)

#### OllamaNativeClient (`ollama_native_client.py`)
- Uses official `ollama` Python SDK
- Supports `generate_with_schema()` with native `format=schema`
- Best for structured output with GPT-OSS model
- Config: `provider: "ollama_native"`

#### OllamaClient (`ollama_client.py`)
- Uses httpx for HTTP requests to Ollama API
- Manual JSON parsing required
- Config: `provider: "ollama"`

#### OpenAICompatibleClient (`httpx_client.py`)
- Uses OpenAI SDK with OpenAI-compatible servers
- Supports GPT-OSS and other OpenAI-compatible models
- Config: `provider: "openai"` or `provider: "llama_cpp"`

---

### 5. PDFProcessor (`pdf_processor.py`)

**Type**: Service Class

**Purpose**: Extract text from PDF files

**Key Responsibilities**:
- Support multiple PDF parsing backends
- Handle multi-page PDFs
- Extract tables and text
- Clean and normalize text

**Backends**:
- **pdfplumber** (primary): Better table extraction
- **PyMuPDF** (fallback): Fast text extraction

---

### 6. Data Models (`models.py`)

**Type**: Pydantic Models

**Purpose**: Define the extraction schema and validate data

**Models**:

| Model | Purpose |
|-------|---------|
| `Vendor` | Vendor/supplier information |
| `Customer` | Customer/billing information |
| `LineItem` | Individual invoice line item |
| `BankInfo` | Payment/bank information |
| `ExtractedInvoice` | Complete invoice data |
| `ExtractionResponse` | API response wrapper |
| `HealthResponse` | Health check response |
| `ExtractionProcessResponse` | CRUD process record |

---

### 7. MemoryStore (`crud/memory_store.py`)

**Type**: In-Memory Repository

**Purpose**: CRUD operations for extraction processes

**Data Persistence**: In-memory only (lost on restart)

---

## Data Flow

### Extraction Flow

```
1. Client uploads PDF
   └─▶ POST /extract

2. Flask receives file
   └─▶ Save to temp file

3. ExtractionService.extract_from_file()
   ├─▶ PDFProcessor.extract()
   │   └─▶ Return ExtractedPDF
   ├─▶ Clean text
   └─▶ Try _call_llm_with_schema()
       └─▶ LLMClient.generate_with_schema(response_model=ExtractedInvoice)
           └─▶ If success: return parsed ExtractedInvoice
           └─▶ If fails: fallback to _call_llm()

4. Fallback: Manual extraction
   ├─▶ LLMClient.generate()
   │   └─▶ Return GenerationResult with text
   ├─▶ LLMClient.extract_json()
   │   └─▶ Return parsed dict
   └─▶ ExtractedInvoice(**dict)
       └─▶ Validate with Pydantic

5. Calculate confidence score
   └─▶ calculate_confidence(invoice)

6. Return API response
   └─▶ JSON with extraction data
```

---

## Provider Configuration

### config.yml

```yaml
llm_server:
  provider: "ollama_native"  # or "ollama", "openai", "llama_cpp"
  model_name: "gpt-oss:20b-128k"
  url: "http://localhost:11434"
  timeout: 300
  temperature: 0.1
```

### Available Providers

| Provider | Client | Structured Output | Model Example |
|---------|--------|-------------------|---------------|
| `ollama_native` | OllamaNativeClient | ✅ Yes (native) | gpt-oss:20b-128k |
| `ollama` | OllamaClient | ❌ Manual | qwen2.5-coder:14b |
| `openai` | OpenAICompatibleClient | ⚠️ Via OpenAI SDK | gpt-oss |
| `llama_cpp` | OpenAICompatibleClient | ⚠️ Via OpenAI SDK | llama.cpp server |

---

## Dependencies

```
Flask
  └─▶ flask-cors

pydantic>=2.0
  └─▶ (validation)

pyyaml>=6.0
  └─▶ (config loading)

pdfplumber>=0.11.0
  └─▶ (PDF parsing)

pymupdf>=1.24.0
  └─▶ (PDF parsing fallback)

httpx>=0.27.0
  └─▶ (HTTP client for OllamaClient, OpenAICompatibleClient)

openai>=1.60.0
  └─▶ (OpenAI SDK for OpenAICompatibleClient)

ollama>=0.3.0
  └─▶ (Official Ollama SDK for OllamaNativeClient)

flasgger>=0.9.7
  └─▶ (Swagger UI)

pytest>=7.0.0
  └─▶ (Testing)
```

---

## File Structure

```
invoice-extractor/
├── app.py                      # Flask app factory + routes
├── config.py                   # Configuration loader
├── config.yml                  # YAML configuration
├── requirements.txt            # Dependencies
│
├── models.py                   # Pydantic data models
│
├── pdf_processor.py            # PDF text extraction
│
├── services/
│   ├── __init__.py
│   ├── extraction.py           # ExtractionService orchestrator
│   └── confidence.py           # Confidence score calculator
│
├── crud/
│   ├── __init__.py
│   └── memory_store.py         # In-memory CRUD store
│
├── llm_client/
│   ├── __init__.py
│   ├── base.py                  # LLMClientInterface + helpers
│   ├── factory.py              # Client factory
│   ├── ollama_client.py        # httpx-based Ollama client
│   ├── ollama_native_client.py # Official ollama SDK client
│   └── httpx_client.py         # OpenAI-compatible client
│
├── tests/
│   └── test_extraction.py       # Unit tests
│
└── example/
    └── *.pdf                   # Sample invoices
```

---

## Technology Stack

| Component | Technology |
|-----------|------------|
| Runtime | Python 3.10+ |
| API Framework | Flask 3.0+ |
| Validation | Pydantic 2.0+ |
| PDF Processing | pdfplumber + PyMuPDF |
| LLM Clients | httpx, openai, ollama (official) |
| Local LLM | Ollama with GGUF models |

---

## Confidence Scoring

The confidence score (0.0-1.0) is calculated algorithmically:

| Component | Weight | Description |
|-----------|--------|-------------|
| Field Completeness | 50% | % of critical fields filled |
| Data Consistency | 30% | Valid dates, positive amounts, valid currency |
| Text Quality | 20% | Raw text exists, meaningful line items |

**Levels**: `high` (≥0.85), `medium` (≥0.60), `low` (<0.60)
