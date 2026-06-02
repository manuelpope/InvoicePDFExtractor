"""
In-Memory CRUD Store for Extraction Processes
Uses dict with UUID keys for storage
"""
import uuid
from datetime import datetime
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, asdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class ExtractionProcess:
    """Single extraction process record"""
    id: str
    created_at: datetime
    status: str  # "success" | "failed" | "pending"
    filename: str

    invoice_number: Optional[str] = None
    confidence_score: Optional[float] = None
    processing_time_ms: Optional[float] = None

    extraction_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        d = asdict(self)
        d['created_at'] = self.created_at.isoformat()
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ExtractionProcess':
        """Create from dictionary"""
        data = data.copy()
        if 'created_at' in data and isinstance(data['created_at'], str):
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        return cls(**data)


class MemoryStore:
    """
    In-memory CRUD store for extraction processes.
    Data is lost on service restart.
    """

    def __init__(self):
        """Initialize empty store"""
        self._store: Dict[str, ExtractionProcess] = {}

    def create(
        self,
        filename: str,
        status: str = "pending",
        invoice_number: str = None,
        confidence_score: float = None,
        processing_time_ms: float = None,
        extraction_data: Dict[str, Any] = None,
        error_message: str = None
    ) -> ExtractionProcess:
        """
        Create a new extraction process record.

        Returns:
            ExtractionProcess with generated UUID
        """
        process = ExtractionProcess(
            id=str(uuid.uuid4()),
            created_at=datetime.now(),
            status=status,
            filename=filename,
            invoice_number=invoice_number,
            confidence_score=confidence_score,
            processing_time_ms=processing_time_ms,
            extraction_data=extraction_data,
            error_message=error_message
        )

        self._store[process.id] = process
        logger.info(f"Created extraction process: {process.id}")
        return process

    def get(self, process_id: str) -> Optional[ExtractionProcess]:
        """
        Get extraction process by ID.

        Returns:
            ExtractionProcess or None if not found
        """
        return self._store.get(process_id)

    def list_all(self) -> List[ExtractionProcess]:
        """Get all extraction processes, newest first"""
        return sorted(
            self._store.values(),
            key=lambda p: p.created_at,
            reverse=True
        )

    def list_by_status(self, status: str) -> List[ExtractionProcess]:
        """Get extraction processes filtered by status"""
        return [
            p for p in self._store.values()
            if p.status == status
        ]

    def update(
        self,
        process_id: str,
        status: str = None,
        invoice_number: str = None,
        confidence_score: float = None,
        processing_time_ms: float = None,
        extraction_data: Dict[str, Any] = None,
        error_message: str = None
    ) -> Optional[ExtractionProcess]:
        """
        Update extraction process fields.

        Returns:
            Updated ExtractionProcess or None if not found
        """
        process = self._store.get(process_id)
        if not process:
            return None

        if status is not None:
            process.status = status
        if invoice_number is not None:
            process.invoice_number = invoice_number
        if confidence_score is not None:
            process.confidence_score = confidence_score
        if processing_time_ms is not None:
            process.processing_time_ms = processing_time_ms
        if extraction_data is not None:
            process.extraction_data = extraction_data
        if error_message is not None:
            process.error_message = error_message

        return process

    def delete(self, process_id: str) -> bool:
        """
        Delete extraction process by ID.

        Returns:
            True if deleted, False if not found
        """
        if process_id in self._store:
            del self._store[process_id]
            logger.info(f"Deleted extraction process: {process_id}")
            return True
        return False

    def count(self) -> int:
        """Get total count of processes"""
        return len(self._store)

    def clear(self):
        """Delete all processes (use with caution)"""
        self._store.clear()
        logger.info("Cleared all extraction processes")