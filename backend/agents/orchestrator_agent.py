"""
Orchestrator agent (LangGraph-style) for processing receipts end-to-end.

Responsibilities:
- Coordinate OCR -> Enrichment -> Matching -> Validation -> Create suggestions/logs
- Work with mock or real AI based on configuration
- Create processing logs at each step
- Handle retries and error logging

Notes:
- Designed to work with or without OpenAI (USE_MOCK_AI in settings)
- Uses repository layer for persistence
- TODO: Replace in-process orchestration with distributed workflow (e.g., Celery / Cloud Workflows) for production
"""

from __future__ import annotations

import asyncio
import time
from typing import Any, Dict, List, Optional, TypedDict

from loguru import logger

from backend.config import get_settings
from backend.database.repositories.receipt_repo import ReceiptRepository
from backend.database.repositories.po_repo import PORepository
from backend.database.repositories.invoice_repo import InvoiceRepository

from backend.agents.ocr_agent import OCRAgent
from backend.agents.enrichment_agent import EnrichmentAgent
from backend.agents.matching_agent import MatchingAgent

settings = get_settings()


class AgentState(TypedDict, total=False):
    receipt_id: str
    ocr_result: Dict[str, Any]
    enriched_result: Dict[str, Any]
    suggestions: List[Dict[str, Any]]
    invoice_id: Optional[str]
    current_step: Optional[str]
    errors: List[str]


class OrchestratorAgent:
    """
    Coordinates the processing pipeline for a receipt.

    Public methods:
    - process_receipt(receipt_id)
    """

    def __init__(self) -> None:
        self.ocr_agent = OCRAgent(use_mock=settings.USE_MOCK_OCR)
        self.enrichment_agent = EnrichmentAgent(use_mock=settings.USE_MOCK_AI)
        self.matching_agent = MatchingAgent()
        self.receipt_repo = ReceiptRepository()
        self.po_repo = PORepository()
        self.invoice_repo = InvoiceRepository()

    async def _log_step(self, receipt_id: str, agent: str, action: str, status: str, details: Optional[str] = None, duration_ms: Optional[int] = None) -> None:
        """
        Save a processing log entry using receipt repository.
        """
        try:
            await self.receipt_repo.save_processing_log(receipt_id, agent, action, status, details, duration_ms)
        except Exception:
            logger.exception("Failed to persist processing log for receipt=%s", receipt_id)

    async def process_receipt(self, receipt_id: str) -> Dict[str, Any]:
        """
        Full synchronous processing of a receipt:
        1. Update status -> PROCESSING
        2. OCR extraction
        3. Enrichment (fill missing fields)
        4. Matching against POs
        5. Persist suggestions and OCR data
        6. Update status -> PROCESSED or FAILED

        Returns a summary dict with outcomes.
        """
        state: AgentState = {"receipt_id": receipt_id, "errors": []}
        start_time = time.time()
        await self.receipt_repo.update_status(receipt_id, "PROCESSING")
        await self._log_step(receipt_id, "orchestrator", "start", "SUCCESS", f"Started processing receipt {receipt_id}")

        # OCR
        try:
            t0 = time.time()
            ocr_result = await self.ocr_agent.extract(receipt_id)
            state["ocr_result"] = ocr_result
            dt = int((time.time() - t0) * 1000)
            await self._log_step(receipt_id, "ocr_agent", "extract", "SUCCESS", f"OCR completed with confidence={ocr_result.get('overall_confidence')}", dt)
        except Exception as e:
            logger.exception("OCR failed for receipt=%s", receipt_id)
            state["errors"].append(str(e))
            await self._log_step(receipt_id, "ocr_agent", "extract", "FAILED", str(e))
            await self.receipt_repo.update_status(receipt_id, "FAILED")
            return {"status": "FAILED", "errors": state["errors"]}

        # Persist OCR
        try:
            await self.receipt_repo.save_ocr_data(receipt_id, state["ocr_result"])
        except Exception as e:
            logger.exception("Failed to save OCR data for receipt=%s", receipt_id)
            state["errors"].append(str(e))
            await self._log_step(receipt_id, "persistence", "save_ocr", "FAILED", str(e))

        # Enrichment
        try:
            t0 = time.time()
            enriched = await self.enrichment_agent.enrich(state["ocr_result"])
            state["enriched_result"] = enriched
            dt = int((time.time() - t0) * 1000)
            await self._log_step(receipt_id, "enrichment_agent", "enrich", "SUCCESS", "Enrichment completed", dt)
        except Exception as e:
            logger.exception("Enrichment failed for receipt=%s", receipt_id)
            state["errors"].append(str(e))
            await self._log_step(receipt_id, "enrichment_agent", "enrich", "FAILED", str(e))
            enriched = state.get("ocr_result", {})

        # Matching
        try:
            t0 = time.time()
            # Load open POs
            open_pos = await self.po_repo.get_all_open()
            suggestions = await self.matching_agent.match(enriched, open_pos)
            state["suggestions"] = suggestions
            dt = int((time.time() - t0) * 1000)
            await self._log_step(receipt_id, "matching_agent", "match", "SUCCESS", f"Found {len(suggestions)} suggestions", dt)
        except Exception as e:
            logger.exception("Matching failed for receipt=%s", receipt_id)
            state["errors"].append(str(e))
            await self._log_step(receipt_id, "matching_agent", "match", "FAILED", str(e))
            suggestions = []

        # Persist suggestions
        try:
            await self.receipt_repo.save_match_suggestions(receipt_id, suggestions)
        except Exception as e:
            logger.exception("Failed to save match suggestions for receipt=%s", receipt_id)
            state["errors"].append(str(e))
            await self._log_step(receipt_id, "persistence", "save_suggestions", "FAILED", str(e))

        # Finalize
        final_status = "PROCESSED" if not state["errors"] else "FAILED"
        await self.receipt_repo.update_status(receipt_id, final_status)
        total_ms = int((time.time() - start_time) * 1000)
        await self._log_step(receipt_id, "orchestrator", "complete", "SUCCESS" if final_status == "PROCESSED" else "FAILED", f"Completed in {total_ms}ms", total_ms)

        return {"status": final_status, "ocr": state.get("ocr_result"), "suggestions": state.get("suggestions", []), "errors": state["errors"]}