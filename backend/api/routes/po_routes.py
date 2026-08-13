"""
Purchase Order routes for Intelligent Invoice Processing POC.

Endpoints:
- GET /purchase-orders/
- GET /purchase-orders/{po_id}
- GET /purchase-orders/{po_id}/items
"""

from __future__ import annotations

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from backend.database.repositories.po_repo import PORepository

router = APIRouter(tags=["purchase-orders"])


@router.get("/purchase-orders/", summary="List purchase orders")
async def list_pos(skip: int = 0, limit: int = 50, status: Optional[str] = Query(None), vendor_name: Optional[str] = Query(None)):
    repo = PORepository()
    # Simple listing: if vendor_name provided, search by vendor; otherwise list OPEN by default
    if vendor_name:
        pos = await repo.search_by_vendor(vendor_name)
    else:
        # For POC show OPEN by default, otherwise return all if status explicitly provided
        if status:
            # no direct method to filter arbitrary status; fetch all and filter in-memory (POC)
            all_pos = await repo.get_all_open() if status == "OPEN" else []
            pos = [p for p in all_pos if (p.status == status)]
        else:
            pos = await repo.get_all_open()
    out = []
    for p in pos[skip: skip + limit]:
        out.append({
            "id": p.id,
            "poNumber": p.poNumber,
            "vendor_id": getattr(p, "vendor_id", None),
            "totalAmount": float(p.totalAmount) if p.totalAmount is not None else None,
            "currency_code": p.currency_code,
            "status": p.status,
        })
    return {"items": out, "count": len(out)}


@router.get("/purchase-orders/{po_id}", summary="Get PO details")
async def get_po(po_id: str):
    repo = PORepository()
    po = await repo.get_with_items(po_id)
    if not po:
        raise HTTPException(status_code=404, detail="Purchase Order not found")
    items = []
    for it in getattr(po, "items", []) or []:
        items.append({
            "id": it.id,
            "lineNumber": it.lineNumber,
            "description": it.description,
            "quantity": float(it.quantity) if it.quantity is not None else None,
            "unitPrice": float(it.unitPrice) if it.unitPrice is not None else None,
            "totalPrice": float(it.totalPrice) if it.totalPrice is not None else None,
            "materialCode": it.materialCode,
        })
    resp = {
        "id": po.id,
        "poNumber": po.poNumber,
        "vendor_id": getattr(po, "vendor_id", None),
        "totalAmount": float(po.totalAmount) if po.totalAmount is not None else None,
        "currency_code": po.currency_code,
        "status": po.status,
        "items": items,
    }
    return resp


@router.get("/purchase-orders/{po_id}/items", summary="Get PO line items")
async def get_po_items(po_id: str):
    repo = PORepository()
    po = await repo.get_with_items(po_id)
    if not po:
        raise HTTPException(status_code=404, detail="Purchase Order not found")
    items = []
    for it in getattr(po, "items", []) or []:
        items.append({
            "id": it.id,
            "lineNumber": it.lineNumber,
            "description": it.description,
            "quantity": float(it.quantity) if it.quantity is not None else None,
            "unitPrice": float(it.unitPrice) if it.unitPrice is not None else None,
            "totalPrice": float(it.totalPrice) if it.totalPrice is not None else None,
            "materialCode": it.materialCode,
        })
    return {"items": items, "count": len(items)}