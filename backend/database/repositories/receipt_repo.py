"""
Async repository for Receipt-related database operations.

Provides:
- save_receipt(filename, content, mime_type) -> Receipt
- get_by_id(receipt_id) -> Receipt
- update_status(receipt_id, status) -> Receipt
- get_all(skip, limit, status_filter) -> List[Receipt]
- save_ocr_data(receipt_id, ocr_result) -> OCRExtractedData
- get_ocr_data(receipt_id) -> OCRExtractedData
- save_match_suggestions(receipt_id, suggestions) -> List[MatchSuggestion]
- get_suggestions(receipt_id) -> List[MatchSuggestion]
- save_processing_log(receipt_id, agent, action, status, details)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from datetime import datetime, date
from types import SimpleNamespace

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from backend.database.models import (
    Receipt,
    OCRExtractedData,
    ExtractedLineItem,
    MatchSuggestion,
    ProcessingLog,
)
from backend.database.connection import get_session_factory


class ReceiptRepository:
    """
    Repository encapsulating Receipt DB operations.
    """

    def __init__(self, session: Optional[AsyncSession] = None):
        self._external_session = session

    async def _get_session(self) -> AsyncSession:
        if self._external_session is not None:
            return self._external_session
        factory = get_session_factory()
        return factory()

    async def save_receipt(self, fileName: str, content: bytes, mimeType: str, uploadedBy: Optional[str] = None) -> Receipt:
        """
        Save a new receipt and return the ORM object.
        content: raw bytes (store as binary). For POC base64 may be used in API layer.
        """
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            receipt = Receipt(
                fileName=fileName,
                fileContent=content,
                mimeType=mimeType,
                fileSize=len(content) if content is not None else 0,
                status="UPLOADED",
                uploadedBy=uploadedBy,
            )
            session.add(receipt)
            if own_session:
                await session.commit()
                await session.refresh(receipt)
            else:
                await session.flush()
            logger.info("Saved receipt id=%s file=%s", receipt.id, fileName)
            return receipt
        finally:
            if own_session:
                await session.close()

    async def get_by_id(self, receipt_id: str) -> Optional[Receipt]:
        """
        Retrieve receipt by id.
        """
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            stmt = select(Receipt).where(Receipt.id == receipt_id)
            result = await session.execute(stmt)
            receipt = result.scalars().first()
            return receipt
        finally:
            if own_session:
                await session.close()

    async def update_status(self, receipt_id: str, status: str) -> Optional[Receipt]:
        """
        Update receipt status and return updated object.
        """
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            stmt = update(Receipt).where(Receipt.id == receipt_id).values(status=status, modifiedAt=datetime.utcnow())
            await session.execute(stmt)
            if own_session:
                await session.commit()
            # return refreshed object
            stmt2 = select(Receipt).where(Receipt.id == receipt_id)
            res = await session.execute(stmt2)
            receipt = res.scalars().first()
            logger.info("Updated receipt %s status=%s", receipt_id, status)
            return receipt
        finally:
            if own_session:
                await session.close()

    async def get_all(self, skip: int = 0, limit: int = 50, status_filter: Optional[str] = None) -> List[Receipt]:
        """
        List receipts with optional status filter and pagination.
        """
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            stmt = select(Receipt)
            if status_filter:
                stmt = stmt.where(Receipt.status == status_filter)
            stmt = stmt.offset(skip).limit(limit).order_by(Receipt.createdAt.desc())
            result = await session.execute(stmt)
            receipts = result.scalars().all()
            return receipts
        finally:
            if own_session:
                await session.close()

    async def save_ocr_data(self, receipt_id: str, ocr_result: Dict[str, Any]) -> OCRExtractedData:
        """
        Save OCR result for a receipt. ocr_result is expected to be a dict matching OCRExtractedData fields.
        Also saves extracted line items if present.
        """
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            # Normalize invoice date to Python date for SQLite compatibility
            invoice_date_val = ocr_result.get("invoice_date")
            invoice_date_parsed: Optional[date] = None
            if isinstance(invoice_date_val, date):
                invoice_date_parsed = invoice_date_val
            elif isinstance(invoice_date_val, datetime):
                invoice_date_parsed = invoice_date_val.date()
            elif isinstance(invoice_date_val, str):
                # try common formats
                for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%m/%d/%Y"):
                    try:
                        invoice_date_parsed = datetime.strptime(invoice_date_val.strip(), fmt).date()
                        break
                    except Exception:
                        invoice_date_parsed = None
                # last resort: try ISO parse
                if invoice_date_parsed is None:
                    try:
                        invoice_date_parsed = datetime.fromisoformat(invoice_date_val.strip()).date()
                    except Exception:
                        invoice_date_parsed = None

            ocr = OCRExtractedData(
                receipt_id=receipt_id,
                invoiceNumber=ocr_result.get("invoice_number"),
                invoiceDate=invoice_date_parsed,
                vendorName=ocr_result.get("vendor_name"),
                totalAmount=ocr_result.get("total_amount"),
                taxAmount=ocr_result.get("tax_amount"),
                currency=ocr_result.get("currency"),
                confidence=ocr_result.get("overall_confidence"),
                missingFields=",".join(ocr_result.get("missing_fields", [])) if ocr_result.get("missing_fields") else None,
                rawText=ocr_result.get("raw_text"),
                isEnriched=ocr_result.get("is_enriched", False),
            )
            session.add(ocr)
            await session.flush()
            # line items
            line_items = ocr_result.get("line_items", [])
            for li in line_items:
                eli = ExtractedLineItem(
                    ocr_id=ocr.id,
                    description=li.get("description"),
                    quantity=li.get("quantity"),
                    unitPrice=li.get("unitPrice"),
                    totalPrice=li.get("totalPrice"),
                    confidence=li.get("confidence"),
                )
                session.add(eli)
            if own_session:
                await session.commit()
                await session.refresh(ocr)
            else:
                await session.flush()
            logger.info("Saved OCR data id=%s for receipt=%s", ocr.id, receipt_id)
            return ocr
        finally:
            if own_session:
                await session.close()

    async def get_ocr_data(self, receipt_id: str) -> Optional[SimpleNamespace]:
        """
        Retrieve OCR data for a receipt and eagerly load line items.

        Returns a SimpleNamespace with fields matching the OCRResultSchema and an
        in-memory list 'line_items' so callers can safely access data without a DB session.
        """
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            stmt = select(OCRExtractedData).where(OCRExtractedData.receipt_id == receipt_id)
            result = await session.execute(stmt)
            o = result.scalars().first()
            if not o:
                return None

            # Load extracted line items for this OCR entry
            stmt_li = select(ExtractedLineItem).where(ExtractedLineItem.ocr_id == o.id)
            res_li = await session.execute(stmt_li)
            lis = res_li.scalars().all()

            line_items = []
            for li in lis:
                line_items.append(
                    SimpleNamespace(
                        description=li.description,
                        quantity=float(li.quantity) if li.quantity is not None else None,
                        unitPrice=float(li.unitPrice) if li.unitPrice is not None else None,
                        totalPrice=float(li.totalPrice) if li.totalPrice is not None else None,
                        confidence=float(li.confidence) if li.confidence is not None else None,
                    )
                )

            ns = SimpleNamespace(
                id=o.id,
                invoiceNumber=o.invoiceNumber,
                invoiceDate=o.invoiceDate,
                vendorName=o.vendorName,
                totalAmount=o.totalAmount,
                taxAmount=o.taxAmount,
                currency=o.currency,
                confidence=o.confidence,
                missingFields=o.missingFields,
                rawText=o.rawText,
                isEnriched=o.isEnriched,
                line_items=line_items,
            )

            return ns
        finally:
            if own_session:
                await session.close()

    async def save_match_suggestions(self, receipt_id: str, suggestions: List[Dict[str, Any]]) -> List[MatchSuggestion]:
        """
        Persist generated match suggestions for a receipt.
        Each suggestion dict should include suggestedPO_id, matchScore, matchReason, missingFields, suggestedValues, status
        """
        session = await self._get_session()
        own_session = self._external_session is None
        created: List[MatchSuggestion] = []
        try:
            for s in suggestions:
                ms = MatchSuggestion(
                    receipt_id=receipt_id,
                    suggestedPO_id=s.get("suggestedPO_id"),
                    matchScore=s.get("matchScore"),
                    matchReason=s.get("matchReason"),
                    missingFields=s.get("missingFields"),
                    suggestedValues=s.get("suggestedValues"),
                    status=s.get("status", "PENDING"),
                )
                session.add(ms)
                created.append(ms)
            if own_session:
                await session.commit()
                for ms in created:
                    await session.refresh(ms)
            else:
                await session.flush()
            logger.info("Saved %d match suggestions for receipt=%s", len(created), receipt_id)
            return created
        finally:
            if own_session:
                await session.close()

    async def get_suggestions(self, receipt_id: str) -> List[MatchSuggestion]:
        """
        Retrieve match suggestions for a receipt.
        """
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            stmt = select(MatchSuggestion).where(MatchSuggestion.receipt_id == receipt_id).order_by(MatchSuggestion.matchScore.desc())
            result = await session.execute(stmt)
            suggestions = result.scalars().all()
            return suggestions
        finally:
            if own_session:
                await session.close()

    async def save_processing_log(self, receipt_id: str, agent: str, action: str, status: str, details: Optional[str] = None, duration: Optional[int] = None) -> ProcessingLog:
        """
        Save a processing log entry for a receipt.
        """
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            log = ProcessingLog(
                receipt_id=receipt_id,
                agentName=agent,
                action=action,
                status=status,
                details=details,
                duration=duration,
            )
            session.add(log)
            if own_session:
                await session.commit()
                await session.refresh(log)
            else:
                await session.flush()
            logger.info("Saved processing log for receipt=%s action=%s status=%s", receipt_id, action, status)
            return log
        finally:
            if own_session:
                await session.close()