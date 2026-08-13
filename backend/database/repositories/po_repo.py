"""
Async repository for PurchaseOrder operations.

Provides:
- get_all_open() -> List[PurchaseOrder]
- get_by_id(po_id) -> PurchaseOrder
- get_with_items(po_id) -> PurchaseOrder (with line items)
- update_status(po_id, status)
- search_by_vendor(vendor_name) -> List[PurchaseOrder]
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from types import SimpleNamespace

from sqlalchemy import select, update, text
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from backend.database.models import PurchaseOrder, POItem, Vendor
from backend.database.connection import get_session_factory


class PORepository:
    """
    Repository for Purchase Order read/update operations.

    For the local SQLite POC we sometimes need to avoid SQLAlchemy ORM datetime
    parsing issues (e.g., timestamps with 'Z'). get_all_open therefore uses
    raw SQL and returns lightweight SimpleNamespace objects that the matching
    agent can consume (id, poNumber, totalAmount, vendor.name, items[*].description).
    """

    def __init__(self, session: Optional[AsyncSession] = None):
        self._external_session = session

    async def _get_session(self) -> AsyncSession:
        if self._external_session is not None:
            return self._external_session
        factory = get_session_factory()
        return factory()

    async def get_all_open(self) -> List[PurchaseOrder]:
        """
        Return all purchase orders with status OPEN (for matching).

        We return lightweight SimpleNamespace objects to avoid ORM datetime parsing
        and to provide only the fields the matching agent needs.
        """
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            # Raw SQL to avoid ORM timestamp parsing and to be resilient to CDS naming
            stmt = text(
                "SELECT ID as id, poNumber, vendor_ID as vendor_id, totalAmount "
                "FROM procurement_PurchaseOrder WHERE status = :st"
            )
            res = await session.execute(stmt, {"st": "OPEN"})
            rows = res.fetchall()

            # Build vendor map
            vres = await session.execute(text("SELECT ID as id, name FROM procurement_Vendor"))
            vendor_rows = vres.fetchall()
            vendors = {r[0]: r[1] for r in vendor_rows}

            # Load items per PO
            items_map = {}
            for r in rows:
                po_id = r[0]
                ires = await session.execute(
                    text(
                        "SELECT ID as id, po_ID as po_id, lineNumber, description, quantity, unitPrice, totalPrice "
                        "FROM procurement_POItem WHERE po_ID = :pid"
                    ),
                    {"pid": po_id},
                )
                item_rows = ires.fetchall()
                items = []
                for it in item_rows:
                    items.append(
                        SimpleNamespace(
                            id=it[0],
                            po_id=it[1],
                            lineNumber=it[2],
                            description=it[3],
                            quantity=it[4],
                            unitPrice=it[5],
                            totalPrice=it[6],
                        )
                    )
                items_map[po_id] = items

            result_pos: List[SimpleNamespace] = []
            for r in rows:
                po_id = r[0]
                poNumber = r[1]
                totalAmount = float(r[3] or 0.0)
                vendor_id = r[2]
                po_obj = SimpleNamespace(
                    id=po_id,
                    poNumber=poNumber,
                    totalAmount=totalAmount,
                    vendor=SimpleNamespace(name=vendors.get(vendor_id) or ""),
                    items=items_map.get(po_id, []),
                )
                result_pos.append(po_obj)

            return result_pos
        finally:
            if own_session:
                await session.close()

    async def get_by_id(self, po_id: str) -> Optional[PurchaseOrder]:
        """
        Return a PO by id.
        """
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            stmt = select(PurchaseOrder).where(PurchaseOrder.id == po_id)
            res = await session.execute(stmt)
            po = res.scalars().first()
            return po
        finally:
            if own_session:
                await session.close()

    async def get_with_items(self, po_id: str) -> Optional[PurchaseOrder]:
        """
        Load PO and its line items.
        """
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            # relationship loading via default relationships in ORM
            stmt = select(PurchaseOrder).where(PurchaseOrder.id == po_id)
            res = await session.execute(stmt)
            po = res.scalars().first()
            # Access items attribute will lazy-load if needed within session scope
            if po:
                _ = po.items  # ensure items are available while session is open
            return po
        finally:
            if own_session:
                await session.close()

    async def update_status(self, po_id: str, status: str) -> None:
        """
        Update status of PurchaseOrder.
        """
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            stmt = update(PurchaseOrder).where(PurchaseOrder.id == po_id).values(status=status)
            await session.execute(stmt)
            if own_session:
                await session.commit()
            logger.info("Updated PO %s status=%s", po_id, status)
        finally:
            if own_session:
                await session.close()

    async def search_by_vendor(self, vendor_name: str) -> List[PurchaseOrder]:
        """
        Search POs by vendor name (case-insensitive contains).
        """
        session = await self._get_session()
        own_session = self._external_session is None
        try:
            # Join with vendor table to filter by vendor name
            stmt = select(PurchaseOrder).join(Vendor).where(Vendor.name.ilike(f"%{vendor_name}%"))
            res = await session.execute(stmt)
            pos = res.scalars().all()
            return pos
        finally:
            if own_session:
                await session.close()