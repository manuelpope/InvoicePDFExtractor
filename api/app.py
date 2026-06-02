"""
Invoice PDF Extractor - Flask API with Swagger
REST API for invoice extraction with in-memory CRUD
"""
import logging
import sys
from pathlib import Path

from flasgger import Swagger
from flask import Flask
from flask_cors import CORS

from api.config import load_config
from api.crud import MemoryStore
from api.errors import register_error_handlers
from api.builders import ResponseBuilder
from core import create_llm_client
from core.extraction import ExtractionService, PDFProcessorFactory
from api.services import HealthService, ExtractionService as APIExtractionService
from api.validators import PDFValidator
from api.routes import (
    create_health_blueprint,
    create_extraction_blueprint,
    create_extractions_blueprint
)

sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_app(config_path: str = None) -> Flask:
    """Create and configure Flask application"""
    if config_path is None:
        config_path = str(Path(__file__).parent.parent / "shared" / "config.yml")

    app = Flask(__name__)

    config = load_config(config_path)
    app_config = config.get('app', {})
    app.config['MAX_CONTENT_LENGTH'] = app_config.get('max_content_length', 16 * 1024 * 1024)
    app.config['UPLOAD_FOLDER'] = app_config.get('upload_folder', 'uploads')
    app.config['TEMP_FOLDER'] = app_config.get('temp_folder', 'temp')

    Path(app.config['UPLOAD_FOLDER']).mkdir(parents=True, exist_ok=True)
    Path(app.config['TEMP_FOLDER']).mkdir(parents=True, exist_ok=True)

    CORS(app)

    llm_client = create_llm_client(config)
    pdf_processor = PDFProcessorFactory.create(config=config)
    core_extraction = ExtractionService(llm_client, pdf_processor, config)
    store = MemoryStore()

    health_service = HealthService(
        llm_client=llm_client,
        store=store,
        pdf_processor=config.get('extraction', {}).get('pdf_processor', 'markitdown')
    )

    api_extraction_service = APIExtractionService(
        core_extraction=core_extraction,
        store=store,
        pdf_validator=PDFValidator(),
        temp_folder=app.config['TEMP_FOLDER']
    )

    app.register_blueprint(create_health_blueprint(health_service))
    app.register_blueprint(create_extraction_blueprint(api_extraction_service))
    app.register_blueprint(create_extractions_blueprint(store))

    register_error_handlers(app)

    swagger_config = {
        "headers": [],
        "specs": [
            {
                "endpoint": "apispec",
                "route": "/apispec.json",
                "rule_filter": lambda rule: True,
                "model_filter": lambda tag: True,
            }
        ],
        "static_url_path": "/flasgger_static",
        "swagger_ui": True,
        "specs_route": "/api-docs"
    }

    swagger_template = {
        "swagger": "2.0",
        "info": {
            "title": "Invoice PDF Extractor API",
            "description": "Extract structured data from invoice PDFs using LLM",
            "version": "1.1.0"
        },
        "basePath": "/",
        "schemes": ["http"],
    }

    Swagger(app, config=swagger_config, template=swagger_template)

    return app


app = create_app()


if __name__ == '__main__':
    config_path = str(Path(__file__).parent.parent / "shared" / "config.yml")
    config = load_config(config_path)
    app_config = config.get('app', {})

    app.run(
        host=app_config.get('host', '0.0.0.0'),
        port=app_config.get('port', 5000),
        debug=app_config.get('debug', False)
    )