# Invoice PDF Extractor

A robust, language-agnostic invoice extraction system that processes PDF invoices from any country/language and returns standardized JSON with English field names. Built with performance-first local LLM inference through Ollama, ensuring privacy, speed, and zero API costs.

## Features

- **Language Agnostic**: Works with invoices in Spanish, English, French, German, and any other language
- **Standardized Output**: Always returns JSON with English field names, regardless of source format
- **Local Processing**: Uses Ollama as the local inference runtime - no API calls, no data leaves your machine
- **Privacy First**: Your invoices never leave your server
- **REST API**: Simple Flask API with Swagger documentation
- **High Confidence**: MarkItDown extraction + simple prompts = 0.94-0.98 confidence

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Flask API                                │
│                    (api/app.py)                                 │
├─────────────────────────────────────────────────────────────────┤
│  Routes    │  Services   │  Validators  │  Builders  │  Errors   │
├─────────────────────────────────────────────────────────────────┤
│                         Core Layer                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ Extraction  │  │   Parsing    │  │   LLM Client         │  │
│  │ Service     │  │   (JSON)     │  │   (LiteLLM/Ollama)   │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │   PDF        │  │  Confidence  │  │   Models             │  │
│  │  Processing  │  │  Calculator  │  │   (Pydantic)         │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### Directory Structure

```
invoice-extractor/
├── api/                    # Flask API layer
│   ├── app.py             # Application entry point
│   ├── config.py         # API configuration
│   ├── routes/           # HTTP handlers (thin)
│   ├── services/         # API-level business logic
│   ├── validators/      # Input validation
│   ├── builders/         # Response construction
│   ├── errors/          # Generic error handlers
│   └── crud/           # In-memory store
│
├── core/                  # Business logic layer
│   ├── __init__.py      # Exports + backward compat
│   ├── models.py        # PDFPage, ExtractedInvoice, LLMGenerationResult
│   ├── extraction/      # Extraction orchestration + DI
│   │   ├── interfaces.py            # Abstract interfaces
│   │   ├── extraction_service.py   # Thin orchestration
│   │   └── pdf_processor_factory.py # Factory pattern
│   ├── pdf_processing/   # PDF text extraction
│   │   ├── pdf_processor.py         # pdfplumber/pymupdf
│   │   ├── markitdown_processor.py # MarkItDown (default)
│   │   └── text_cleaner.py        # Text normalization
│   ├── llm_client/      # LLM client implementations
│   │   ├── base.py              # Abstract interface + utilities
│   │   ├── factory.py           # create_llm_client()
│   │   ├── litellm_client.py   # LiteLLM (default)
│   │   ├── ollama_client.py    # Ollama HTTP
│   │   └── ollama_native_client.py
│   ├── parsing/         # JSON parsing
│   │   ├── config_loader.py  # YAML config loader
│   │   ├── fixers.py        # Fix functions
│   │   └── json_parser.py   # Main parser
│   └── confidence/      # Confidence scoring
│
├── shared/               # Shared configuration
│   └── config.yml      # Main config file
│
├── tests/               # Unit tests (51 tests passing)
│   ├── test_extraction.py
│   └── test_parsing.py
│
└── example/             # Example invoices
```

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com) running on `localhost:11434`
- Model: `MFDoom/deepseek-coder-v2-tool-calling:16b` (deepseek-coder-v2 fine-tune for tool/JSON-schema structured output, ~9GB)

## Installation

### Option A — Docker (recommended for production / team use)

The repo ships a multi-stage `Dockerfile` and a Compose stack that bundles
**the app + Ollama** so the whole system comes up with one command. The
compose file is GPU-vendor aware: pick the overlay that matches your
hardware.

```bash
# 1. CPU-only (works on any host with Docker)
docker compose up --build

# 2. NVIDIA GPU (requires nvidia-container-toolkit on the host)
docker compose -f docker-compose.yml -f docker/compose.nvidia.yml up --build

# 3. AMD GPU / ROCm (RDNA / Navi cards; requires ROCm on the host)
docker compose -f docker-compose.yml -f docker/compose.amd.yml up --build
```

What you get:

- `app` — Flask API on `http://localhost:5001` (Swagger at `/api-docs`).
- `ollama` — Ollama server, model persisted in a named volume.
- `ollama-pull` — one-shot sidecar that downloads
  `MFDoom/deepseek-coder-v2-tool-calling:16b` (~9 GB) the first time.
- `uploads/`, `temp/`, `logs/` are **named volumes** — PDFs never end up in
  the image, and they survive container restarts.

To use a different model without rebuilding, override the env var:

```bash
MODEL=llama3.1:8b docker compose up --build
```

> Tip: the `app` container reaches Ollama via the internal DNS name
> `ollama:11434`; you don't need to change `shared/config.yml` for the
> default setup.

### Option B — Local install with [uv](https://docs.astral.sh/uv/)

```bash
cd invoice-extractor
uv sync                # creates .venv and installs all deps from pyproject.toml/uv.lock

# Pull the model on the host (Ollama must be running)
ollama serve &
ollama pull MFDoom/deepseek-coder-v2-tool-calling:16b

# Start the API
uv run python -m api.app
```

`uv` reads `.python-version` (3.11), resolves dependencies from
`pyproject.toml`, and uses the lockfile (`uv.lock`) for reproducible
installs. Dev tools (pytest, requests) live in the `dev` group:

```bash
uv sync --group dev     # install dev deps too
uv run pytest          # run tests
```

#### Option B — using pip + venv

```bash
cd invoice-extractor
python -m venv venv
source venv/bin/activate

pip install -r requirements.txt
```

`requirements.txt` is kept in sync with `pyproject.toml` for pip-only workflows.

### 2. Configure

Edit `shared/config.yml`:

```yaml
app:
  host: "0.0.0.0"
  port: 5001
  debug: false

llm_server:
  provider: "ollama"
  url: "http://localhost:11434"
  model_name: "MFDoom/deepseek-coder-v2-tool-calling:16b"
  timeout: 180

extraction:
  pdf_processor: "markitdown"  # or "pdfplumber"
  pdf_max_pages: 50
  truncation_chars: 8000
```

### 3. Start Ollama and pull the model

```bash
# Install Ollama (Linux): https://ollama.com/download
ollama serve &                       # runs on http://localhost:11434
ollama pull MFDoom/deepseek-coder-v2-tool-calling:16b
```

## Usage

### Start the API

```bash
cd invoice-extractor
PYTHONPATH=. python -m api.app
```

API available at `http://localhost:5001`

Swagger docs at `http://localhost:5001/api-docs`

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check with LLM status |
| `/extract` | POST | Extract invoice from PDF |
| `/extractions` | GET | List all extractions |
| `/extractions/<id>` | GET | Get extraction details |
| `/extractions/<id>` | DELETE | Delete extraction |

### Example: Extract Invoice

```bash
curl -X POST http://localhost:5001/extract \
  -F "file=@example/04960-62396066.pdf"
```

Response:
```json
{
  "success": true,
  "data": {
    "invoice_number": "INV-XXXX-YYYYYYY",
    "invoice_date": "2026-03-23",
    "vendor": {
      "name": "Example Vendor S.A.",
      "address": "123 Example Street",
      "tax_id": "XX-XXXXXXXXX-X"
    },
    "customer": {
      "name": "Example Customer",
      "tax_id": "XXXXXXXXX"
    },
    "line_items": [...],
    "subtotal": 1000.00,
    "tax_rate": 21.0,
    "tax_amount": 210.00,
    "total": 1210.00,
    "currency": "USD"
  },
  "confidence_score": 0.96,
  "processing_time_ms": 3421.5
}
```

### Python SDK Usage

```python
from core import ExtractionService, PDFProcessorFactory, create_llm_client
from core.config import load_config

config = load_config('shared/config.yml')

llm_client = create_llm_client(config)
pdf_processor = PDFProcessorFactory.create(config=config)
extractor = ExtractionService(llm_client, pdf_processor, config)

invoice, confidence, error = extractor.extract_from_file('invoice.pdf')
print(invoice.model_dump())
```

## Output Schema

```json
{
  "invoice_number": "string or null",
  "invoice_date": "YYYY-MM-DD or null",
  "due_date": "YYYY-MM-DD or null",
  "vendor": {
    "name": "string or null",
    "address": "string or null",
    "tax_id": "string or null",
    "email": "string or null"
  },
  "customer": {
    "name": "string or null",
    "address": "string or null",
    "tax_id": "string or null",
    "email": "string or null"
  },
  "line_items": [
    {
      "description": "string or null",
      "quantity": "float or null",
      "unit_price": "float or null",
      "total": "float or null",
      "unit": "string or null"
    }
  ],
  "subtotal": "float or null",
  "tax_rate": "float or null",
  "tax_amount": "float or null",
  "discount": "float or null",
  "total": "float or null",
  "currency": "ISO 4217 code",
  "payment_terms": "string or null",
  "bank_info": {
    "bank_name": "string or null",
    "account_number": "string or null",
    "routing_number": "string or null",
    "iban": "string or null"
  },
  "notes": "string or null",
  "raw_text_preview": "string"
}
```

## Design Principles

### SOLID Compliance

- **Single Responsibility**: Each module has one job (extraction, parsing, validation)
- **Open/Closed**: Factory pattern for extensible PDF processors and LLM clients
- **Liskov Substitution**: Interfaces allow swapping implementations
- **Interface Segregation**: Thin interfaces (`PDFProcessorInterface`, `LLMClientInterface`)
- **Dependency Inversion**: High-level modules depend on abstractions

### Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| MarkItDown as default | Extracts ~8k more chars than pdfplumber alone |
| Simple prompts | ~2x faster than complex prompts with similar accuracy |
| LiteLLM client | Retry logic, timeout handling, abstraction over providers |
| Factory pattern | Easy to add new PDF processors or LLM clients |

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Project Structure Philosophy

- **api/**: HTTP layer only - thin routes, DI for services
- **core/**: Business logic - pure Python, no HTTP dependencies
- **shared/**: Configuration only - no code, just config files

## Privacy & data handling

Invoices almost always contain PII (tax IDs, addresses, vendor/customer names,
amounts). This repo is designed to keep that data off-disk and off-history:

| Surface | What lives there | Risk | Mitigation |
|---|---|---|---|
| `example/`, `test_data/`, `fixtures/` | Real PDFs people drop in for testing | **High** — hard-coded PII | Ignored in `.gitignore` and `.dockerignore` |
| `uploads/`, `api/uploads/` | Files POSTed to `/extract` | **High** | Named volume in Compose; ignored by git & Docker |
| `temp/`, `api/temp/` | Working files for PDF processors | **Medium** | Named volume; ignored by git & Docker |
| `logs/` | `extractor.log` (may include raw_text_preview) | **Medium** | Named volume; ignored by git & Docker |
| `shared/config.yml` | `api_key` field | **Low** | Empty by default; override via env var |

Quick checklist before pushing to GitHub:

```bash
git status                       # should NOT show example/, temp/, uploads/, logs/
git ls-files | grep -E '(example|test_data|fixtures)/'   # should be empty
```

## GitHub / repository conventions

- Default branch: `main`
- `LICENSE` is MIT — keep it at the repo root
- `uv.lock` is **committed** (reproducible installs)
- `.venv/`, `__pycache__/`, model caches, and uploaded PDFs are **not** committed
- Issues / PRs: <https://github.com/manuelpope/InvoicePDFExtractor>

## License

[MIT](./LICENSE) — see [LICENSE](./LICENSE) for full text.