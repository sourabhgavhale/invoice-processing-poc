"""
Invoice routes for Intelligent Invoice Processing POC.

Endpoints:
- POST /invoices/create-from-suggestion
- POST /invoices/{invoice_id}/approve
- POST /invoices/{invoice_id}/reject
- GET  /invoices/
- GET  /invoices/{invoice_id}
- GET  /invoices/dashboard-stats
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Body, Query
from fastapi.responses import JSONResponse
from loguru import logger
from datetime import datetime

from backend.database.repositories.invoice_repo import InvoiceRepository
from backend.database.repositories.receipt_repo import ReceiptRepository
from backend.database.repositories.po_repo import PORepository
from backend.models import schemas

router = APIRouter(tags=["invoices"])


@router.post("/invoices/create-from-suggestion", summary="Create invoice from match suggestion")
async def create_from_suggestion(suggestionId: str = Body(..., embed=True)):
    """
    Create an invoice using a stored match suggestion.
    For POC we look up the suggestion, its PO and receipt and create an invoice record.
    """
    # Minimal implementation: find suggestion via receipt repo queries
    # In a full implementation a SuggestionRepository would be preferable.
    rece_repo = ReceiptRepository()
    inv_repo = InvoiceRepository()
    po_repo = PORepository()

    # Find suggestion by scanning suggestions table (inefficient but acceptable for POC)
    # Note: We don't have a dedicated repo method to get suggestion by id; use ReceiptRepository to search suggestions.
    # For simplicity, iterate receipts until suggestion found (POC only).
    found = None
    # This is an intentionally simple approach for POC
    # TODO: Add dedicated SuggestionRepository for direct access
    # Search receipts in batches
    skip = 0
    limit = 50
    while True:
        receipts = await rece_repo.get_all(skip=skip, limit=limit)
        if not receipts:
            break
        for r in receipts:
            suggs = await rece_repo.get_suggestions(r.id)
            for s in suggs:
                if getattr(s, "id", None) == suggestionId:
                    found = (r, s)
                    break
            if found:
                break
        if found:
            break
        skip += limit

    if not found:
        raise HTTPException(status_code=404, detail="Suggestion not found")

    receipt, suggestion = found
    po_id = getattr(suggestion, "suggestedPO_id", None)
    po = await po_repo.get_by_id(po_id) if po_id else None

    # Retrieve OCR data
    ocr = await rece_repo.get_ocr_data(receipt.id)

    ocr_dict = {
        "invoice_number": getattr(ocr, "invoiceNumber", None) if ocr else None,
        "invoice_date": getattr(ocr, "invoiceDate", None) if ocr else None,
        "total_amount": float(getattr(ocr, "totalAmount", 0.0)) if ocr and getattr(ocr, "totalAmount", None) is not None else None,
        "tax_amount": float(getattr(ocr, "taxAmount", 0.0)) if ocr and getattr(ocr, "taxAmount", None) is not None else None,
        "currency": getattr(ocr, "currency", None) if ocr else None,
    }

    vendor_id = getattr(po, "vendor_id", None) if po else None

    invoice = await inv_repo.create_invoice(receipt.id, po_id, vendor_id, ocr_dict, score=float(getattr(suggestion, "matchScore", 0.0)), match_type="AI_SUGGESTED")
    return {"invoiceId": invoice.id, "status": invoice.status}


@router.post("/invoices/{invoice_id}/approve", summary="Approve an invoice")
async def approve_invoice(invoice_id: str, comment: Optional[str] = Body(None, embed=True), approver: Optional[str] = Body(None, embed=True)):
    """
    Approve the invoice and record approver and timestamp.
    """
    inv_repo = InvoiceRepository()
    inv = await inv_repo.get_by_id(invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    approver_name = approver or "approver"  # POC: no auth, use provided or placeholder
    updated = await inv_repo.approve(invoice_id, approver_name)
    return {"status": updated.status, "approvedAt": str(updated.approvedAt) if updated.approvedAt else None}


@router.post("/invoices/{invoice_id}/reject", summary="Reject an invoice")
async def reject_invoice(invoice_id: str, reason: str = Body(..., embed=True)):
    """
    Reject the invoice with a reason.
    """
    inv_repo = InvoiceRepository()
    inv = await inv_repo.get_by_id(invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    updated = await inv_repo.reject(invoice_id, reason)
    return {"status": updated.status}


@router.get("/invoices/", summary="List invoices")
async def list_invoices(skip: int = 0, limit: int = 50, status: Optional[str] = Query(None), vendor_id: Optional[str] = Query(None), from_date: Optional[str] = Query(None), to_date: Optional[str] = Query(None)):
    """
    List invoices with optional filters (status, vendor, date range) and pagination.
    """
    inv_repo = InvoiceRepository()
    filters: Dict[str, Any] = {}
    if status:
        filters["status"] = status
    if vendor_id:
        filters["vendor_id"] = vendor_id
    if from_date:
        filters["from_date"] = from_date
    if to_date:
        filters["to_date"] = to_date

    items = await inv_repo.get_all(skip=skip, limit=limit, filters=filters)
    out = []
    for i in items:
        out.append({
            "id": i.id,
            "invoiceNumber": i.invoiceNumber,
            "receiptId": i.receipt_id,
            "purchaseOrderId": i.purchaseOrder_id,
            "vendorId": i.vendor_id,
            "invoiceDate": str(i.invoiceDate) if i.invoiceDate else None,
            "totalAmount": float(i.totalAmount) if i.totalAmount is not None else None,
            "taxAmount": float(i.taxAmount) if i.taxAmount is not None else None,
            "currency": i.currency,
            "status": i.status,
            "matchScore": float(i.matchScore) if i.matchScore is not None else None,
            "matchType": i.matchType,
            "approvedBy": i.approvedBy,
            "approvedAt": str(i.approvedAt) if i.approvedAt else None,
            "rejectionReason": i.rejectionReason,
        })
    return {"items": out, "count": len(out)}


@router.get("/invoices/{invoice_id}", summary="Get invoice details")
async def get_invoice(invoice_id: str):
    inv_repo = InvoiceRepository()
    inv = await inv_repo.get_by_id(invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")

    # Optionally fetch related entities (receipt, PO, OCR) via repos
    rece_repo = ReceiptRepository()
    po_repo = PORepository()
    receipt = await rece_repo.get_by_id(inv.receipt_id) if inv.receipt_id else None
    po = await po_repo.get_with_items(inv.purchaseOrder_id) if inv.purchaseOrder_id else None
    ocr = await rece_repo.get_ocr_data(inv.receipt_id) if inv.receipt_id else None

    ocr_data = None
    if ocr:
        ocr_data = {
            "invoice_number": ocr.invoiceNumber,
            "invoice_date": str(ocr.invoiceDate) if ocr.invoiceDate else None,
            "vendor_name": ocr.vendorName,
            "total_amount": float(ocr.totalAmount) if ocr.totalAmount is not None else None,
            "tax_amount": float(ocr.taxAmount) if ocr.taxAmount is not None else None,
            "currency": ocr.currency,
            "missing_fields": ocr.missingFields.split(",") if ocr.missingFields else [],
        }

    resp = {
        "id": inv.id,
        "invoiceNumber": inv.invoiceNumber,
        "status": inv.status,
        "matchScore": float(inv.matchScore) if inv.matchScore is not None else None,
        "matchType": inv.matchType,
        "approvedBy": inv.approvedBy,
        "approvedAt": str(inv.approvedAt) if inv.approvedAt else None,
        "rejectionReason": inv.rejectionReason,
        "receipt": {"id": receipt.id, "fileName": receipt.fileName} if receipt else None,
        "purchaseOrder": {"id": po.id, "poNumber": po.poNumber} if po else None,
        "ocrData": ocr_data,
    }
    return resp


@router.get("/invoices/dashboard-stats", summary="Get dashboard statistics")
async def dashboard_stats():
    inv_repo = InvoiceRepository()
    stats = await inv_repo.get_dashboard_stats()
    return stats