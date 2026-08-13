"""
Async repository for Invoice-related operations.

Provides:
- create_invoice(receipt_id, po_id, ocr_data, score, type) -> Invoice
- get_by_id(invoice_id) -> Invoice
- approve(invoice_id, approver) -> Invoice
- reject(invoice_id, reason) -> Invoice
- get_all(skip, limit, filters) -> List[Invoice]
- get_dashboard_stats() -> dict
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from datetime import datetime, date

from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from backend.database.models import Invoice, PurchaseOrder, Receipt
from backend.database.connection import get_session_factory


class InvoiceRepository:
    """
    Repository for invoice CRUD and operations.
    """

    def __init__(self, session: Optional[AsyncSession] = None):
        self._external_session = session

    async def _get_session(self) -> AsyncSession:
        if self._external_session is not None:
            return self._external_session
        factory = get_session_factory()
        return factory()

    async def create_invoice(
        self,
        receipt_id: Optional[str],
        po_id: Optional[str],
        vendor_id: Optional[str],
        ocr_data: Optional[Dict[str, Any]],
        score: Optional[float],
        match_type: Optional[str] = None,
    ) -> Invoice:
        """
        Create an invoice record based on provided parameters.
        """
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            invoice = Invoice(
                invoiceNumber=(ocr_data.get("invoice_number") if ocr_data else None),
                receipt_id=receipt_id,
                purchaseOrder_id=po_id,
                vendor_id=vendor_id,
                invoiceDate=(ocr_data.get("invoice_date") if ocr_data else None),
                totalAmount=(ocr_data.get("total_amount") if ocr_data else None),
                taxAmount=(ocr_data.get("tax_amount") if ocr_data else None),
                currency=(ocr_data.get("currency") if ocr_data else None),
                status="DRAFT" if score is None or score < 0.7 else "PENDING",
                matchScore=score,
                matchType=match_type,
            )
            session.add(invoice)
            if own_session:
                await session.commit()
                await session.refresh(invoice)
            else:
                await session.flush()
            logger.info("Created invoice id=%s from receipt=%s", invoice.id, receipt_id)
            return invoice
        finally:
            if own_session:
                await session.close()

    async def get_by_id(self, invoice_id: str) -> Optional[Invoice]:
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            stmt = select(Invoice).where(Invoice.id == invoice_id)
            res = await session.execute(stmt)
            inv = res.scalars().first()
            return inv
        finally:
            if own_session:
                await session.close()

    async def approve(self, invoice_id: str, approver: str) -> Optional[Invoice]:
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            stmt = update(Invoice).where(Invoice.id == invoice_id).values(
                status="APPROVED", approvedBy=approver, approvedAt=datetime.utcnow()
            )
            await session.execute(stmt)
            if own_session:
                await session.commit()
            stmt2 = select(Invoice).where(Invoice.id == invoice_id)
            res = await session.execute(stmt2)
            inv = res.scalars().first()
            logger.info("Invoice %s approved by %s", invoice_id, approver)
            return inv
        finally:
            if own_session:
                await session.close()

    async def reject(self, invoice_id: str, reason: str) -> Optional[Invoice]:
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            stmt = update(Invoice).where(Invoice.id == invoice_id).values(status="REJECTED", rejectionReason=reason)
            await session.execute(stmt)
            if own_session:
                await session.commit()
            stmt2 = select(Invoice).where(Invoice.id == invoice_id)
            res = await session.execute(stmt2)
            inv = res.scalars().first()
            logger.info("Invoice %s rejected reason=%s", invoice_id, reason)
            return inv
        finally:
            if own_session:
                await session.close()

    async def get_all(self, skip: int = 0, limit: int = 50, filters: Optional[Dict[str, Any]] = None) -> List[Invoice]:
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            stmt = select(Invoice)
            if filters:
                if "status" in filters:
                    stmt = stmt.where(Invoice.status == filters["status"])
                if "vendor_id" in filters:
                    stmt = stmt.where(Invoice.vendor_id == filters["vendor_id"])
                if "from_date" in filters:
                    stmt = stmt.where(Invoice.invoiceDate >= filters["from_date"])
                if "to_date" in filters:
                    stmt = stmt.where(Invoice.invoiceDate <= filters["to_date"])
            stmt = stmt.offset(skip).limit(limit).order_by(Invoice.createdAt.desc())
            res = await session.execute(stmt)
            items = res.scalars().all()
            return items
        finally:
            if own_session:
                await session.close()

    async def get_dashboard_stats(self) -> Dict[str, Any]:
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            total_stmt = select(func.count()).select_from(Invoice)
            total = (await session.execute(total_stmt)).scalar_one()
            today = date.today()
            processed_today_stmt = select(func.count()).select_from(Invoice).where(func.date(Invoice.createdAt) == today)
            processed_today = (await session.execute(processed_today_stmt)).scalar_one()
            pending_stmt = select(func.count()).select_from(Invoice).where(Invoice.status == "PENDING")
            pending = (await session.execute(pending_stmt)).scalar_one()
            auto_approved_stmt = select(func.count()).select_from(Invoice).where(Invoice.status == "APPROVED")
            auto_approved = (await session.execute(auto_approved_stmt)).scalar_one()
            # match accuracy: average of matchScore non-null
            accuracy_stmt = select(func.avg(Invoice.matchScore)).where(Invoice.matchScore.isnot(None))
            match_accuracy = (await session.execute(accuracy_stmt)).scalar_one() or 0.0
            return {
                "totalReceipts": int(total),
                "processedToday": int(processed_today),
                "pendingApproval": int(pending),
                "autoApproved": int(auto_approved),
                "matchAccuracy": float(match_accuracy),
            }
        finally:
            if own_session:
                await session.close()