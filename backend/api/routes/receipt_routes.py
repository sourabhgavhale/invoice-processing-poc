"""
Receipt routes for the Intelligent Invoice Processing POC.

Endpoints:
- POST /receipts/upload
- POST /receipts/bulk-upload
- POST /receipts/{receipt_id}/process-ocr
- GET  /receipts/{receipt_id}/status
- GET  /receipts/{receipt_id}/ocr-data
- GET  /receipts/{receipt_id}/suggestions
- GET  /receipts/
"""

from __future__ import annotations

import base64
from typing import List, Optional
from fastapi import APIRouter, UploadFile, File, BackgroundTasks, HTTPException, Query
from fastapi.responses import JSONResponse
from loguru import logger

from backend.database.repositories.receipt_repo import ReceiptRepository
from backend.agents.orchestrator_agent import OrchestratorAgent
from backend.models import schemas

router = APIRouter(tags=["receipts"])

orchestrator = OrchestratorAgent()


@router.post("/receipts/upload", summary="Upload a single receipt")
async def upload_receipt(file: UploadFile = File(...), background_tasks: BackgroundTasks = None, uploadedBy: Optional[str] = None):
    """
    Accept UploadFile, validate basic MIME, save to DB, trigger background OCR processing.
    Returns receipt id and status.
    """
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(content) > 10 * 1024 * 1024:  # 10MB limit for POC
        raise HTTPException(status_code=400, detail="File too large (max 10MB for POC)")

    repo = ReceiptRepository()
    receipt = await repo.save_receipt(file.filename, content, file.content_type or "application/octet-stream", uploadedBy=uploadedBy)

    # Trigger background processing (synchronous POC but run in background to not block upload)
    if background_tasks is not None:
        background_tasks.add_task(orchestrator.process_receipt, receipt.id)
    else:
        # best-effort fire-and-forget
        try:
            # schedule in background loop
            import asyncio
            asyncio.create_task(orchestrator.process_receipt(receipt.id))
        except Exception:
            logger.exception("Failed to schedule background processing for receipt=%s", receipt.id)

    return {"receiptId": receipt.id, "status": receipt.status, "message": "Uploaded and processing started"}


@router.post("/receipts/bulk-upload", summary="Bulk upload multiple receipts")
async def bulk_upload(files: List[UploadFile] = File(...), background_tasks: BackgroundTasks = None, uploadedBy: Optional[str] = None):
    """
    Accept multiple UploadFile objects and process each.
    Returns summary of successes/failures.
    """
    repo = ReceiptRepository()
    items: List[schemas.BulkUploadItem] = []
    succeeded = 0
    failed = 0
    for f in files:
        try:
            content = await f.read()
            receipt = await repo.save_receipt(f.filename, content, f.content_type or "application/octet-stream", uploadedBy=uploadedBy)
            if background_tasks is not None:
                background_tasks.add_task(orchestrator.process_receipt, receipt.id)
            else:
                try:
                    import asyncio
                    asyncio.create_task(orchestrator.process_receipt(receipt.id))
                except Exception:
                    logger.exception("Failed to schedule background task for receipt=%s", receipt.id)
            items.append(schemas.BulkUploadItem(fileName=f.filename, status="OK", receiptId=receipt.id))
            succeeded += 1
        except Exception as e:
            logger.exception("Bulk upload error for file=%s", f.filename)
            items.append(schemas.BulkUploadItem(fileName=f.filename, status="FAILED", message=str(e)))
            failed += 1
    return schemas.BulkUploadResponse(total=len(files), succeeded=succeeded, failed=failed, items=items)


@router.post("/receipts/{receipt_id}/process-ocr", summary="Trigger OCR processing for a receipt")
async def process_ocr(receipt_id: str):
    """
    Trigger OCR processing for a specific receipt. For POC this runs the orchestrator synchronously.
    """
    repo = ReceiptRepository()
    receipt = await repo.get_by_id(receipt_id)
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")
    # Start processing and return job-like summary
    result = await orchestrator.process_receipt(receipt_id)
    return JSONResponse(result)


@router.get("/receipts/{receipt_id}/status", summary="Get processing status for a receipt")
async def get_status(receipt_id: str):
    repo = ReceiptRepository()
    receipt = await repo.get_by_id(receipt_id)
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")
    # Build a simple status object
    ocr = await repo.get_ocr_data(receipt_id)
    progress = 100 if receipt.status == "PROCESSED" else 0
    current_step = "ocr" if ocr is None else "matching"
    return {"status": receipt.status, "currentStep": current_step, "progress": progress}


@router.get("/receipts/{receipt_id}/ocr-data", summary="Get OCR extracted data for a receipt")
async def get_ocr_data(receipt_id: str):
    repo = ReceiptRepository()
    ocr = await repo.get_ocr_data(receipt_id)
    if not ocr:
        raise HTTPException(status_code=404, detail="OCR data not found")
    # Map ORM to OCRResultSchema-like dict
    line_items = []
    for li in getattr(ocr, "line_items", []) or []:
        line_items.append({
            "description": li.description,
            "quantity": float(li.quantity) if li.quantity is not None else None,
            "unitPrice": float(li.unitPrice) if li.unitPrice is not None else None,
            "totalPrice": float(li.totalPrice) if li.totalPrice is not None else None,
            "confidence": float(li.confidence) if li.confidence is not None else None,
        })
    resp = {
        "invoice_number": ocr.invoiceNumber,
        "invoice_date": str(ocr.invoiceDate) if ocr.invoiceDate else None,
        "vendor_name": ocr.vendorName,
        "total_amount": float(ocr.totalAmount) if ocr.totalAmount is not None else None,
        "tax_amount": float(ocr.taxAmount) if ocr.taxAmount is not None else None,
        "currency": ocr.currency,
        "confidence": float(ocr.confidence) if ocr.confidence is not None else None,
        "missing_fields": ocr.missingFields.split(",") if ocr.missingFields else [],
        "raw_text": ocr.rawText,
        "line_items": line_items,
    }
    return resp


@router.get("/receipts/{receipt_id}/suggestions", summary="Get match suggestions for a receipt")
async def get_suggestions(receipt_id: str, top: int = Query(5, ge=1, le=20)):
    repo = ReceiptRepository()
    suggestions = await repo.get_suggestions(receipt_id)
    # Transform ORM suggestions to schema
    out = []
    for s in suggestions[:top]:
        po_id = getattr(s, "suggestedPO_id", None)
        out.append({
            "suggestionId": s.id,
            "poNumber": None,
            "poId": po_id,
            "matchScore": float(s.matchScore) if s.matchScore is not None else None,
            "reason": s.matchReason,
            "missingFields": s.missingFields,
            "suggestedValues": s.suggestedValues,
            "status": s.status,
        })
    return out


@router.get("/receipts/", summary="List receipts")
async def list_receipts(skip: int = 0, limit: int = 50, status: Optional[str] = Query(None)):
    repo = ReceiptRepository()
    receipts = await repo.get_all(skip=skip, limit=limit, status_filter=status)
    out = []
    for r in receipts:
        out.append({
            "id": r.id,
            "fileName": r.fileName,
            "mimeType": r.mimeType,
            "fileSize": r.fileSize,
            "status": r.status,
            "uploadedBy": r.uploadedBy,
            "createdAt": str(r.createdAt) if getattr(r, "createdAt", None) else None,
        })
    return {"items": out, "count": len(out)}