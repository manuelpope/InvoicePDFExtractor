"""
Health Service - Provides health check information
"""
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from api.crud.memory_store import MemoryStore


@dataclass
class HealthInfo:
    """Health check information"""
    status: str
    llm_available: bool
    model_name: str
    extractions_count: int
    version: str
    pdf_processor: str


class HealthService:
    """Service for health check operations"""

    def __init__(
        self,
        llm_client,
        store: "MemoryStore",
        pdf_processor: str = "markitdown"
    ):
        self._llm_client = llm_client
        self._store = store
        self._pdf_processor = pdf_processor

    def get_health(self) -> HealthInfo:
        """
        Get current health status.

        Returns:
            HealthInfo with current status
        """
        llm_available = self._llm_client.health_check()
        model_name = self._llm_client.get_model_name()
        count = self._store.count()

        return HealthInfo(
            status="healthy" if llm_available else "degraded",
            llm_available=llm_available,
            model_name=model_name,
            extractions_count=count,
            version="1.1.0",
            pdf_processor=self._pdf_processor
        )

    def is_healthy(self) -> bool:
        """Check if service is healthy"""
        return self._llm_client.health_check()