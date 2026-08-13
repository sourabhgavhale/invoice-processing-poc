"""
Pydantic v2 schemas for Intelligent Invoice Processing POC.

Contains request/response models and enums that mirror the CAP CDS entities.
All models include type hints and brief docstrings.
"""

from __future__ import annotations

from enum import Enum
from typing import List, Optional
from datetime import date, datetime
from pydantic import BaseModel, Field


# -----------------------
# Enums
# -----------------------
class ReceiptStatus(str, Enum):
    UPLOADED = "UPLOADED"
    PROCESSING = "PROCESSING"
    PROCESSED = "PROCESSED"
    FAILED = "FAILED"


class InvoiceStatus(str, Enum):
    DRAFT = "DRAFT"
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class MatchType(str, Enum):
    AUTO = "AUTO"
    MANUAL = "MANUAL"
    AI_SUGGESTED = "AI_SUGGESTED"


class FraudRisk(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


# -----------------------
# Core entity schemas
# -----------------------
class VendorBase(BaseModel):
    vendorCode: str = Field(..., max_length=20)
    name: str = Field(..., max_length=200)
    address: Optional[str] = Field(None, max_length=500)
    taxID: Optional[str] = Field(None, max_length=50)
    currency_code: Optional[str] = Field(None, max_length=3)
    status: Optional[str] = Field(None)


class VendorResponse(VendorBase):
    id: str


class POItemBase(BaseModel):
    lineNumber: int
    description: Optional[str] = Field(None, max_length=200)
    quantity: float
    unitPrice: float
    totalPrice: Optional[float] = None
    materialCode: Optional[str] = Field(None, max_length=20)


class POItemResponse(POItemBase):
    id: str
    po_id: Optional[str]


class PurchaseOrderBase(BaseModel):
    poNumber: str = Field(..., max_length=20)
    vendor_id: str
    totalAmount: float
    currency_code: Optional[str] = Field(None, max_length=3)
    status: Optional[str] = Field(None)


class PurchaseOrderResponse(PurchaseOrderBase):
    id: str
    items: List[POItemResponse] = []


# -----------------------
# OCR / Extraction schemas
# -----------------------
class ExtractedFieldSchema(BaseModel):
    value: Optional[str]
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    is_enriched: Optional[bool] = False


class ExtractedLineItemSchema(BaseModel):
    description: Optional[ExtractedFieldSchema]
    quantity: Optional[ExtractedFieldSchema]
    unitPrice: Optional[ExtractedFieldSchema]
    totalPrice: Optional[ExtractedFieldSchema]
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)


class OCRResultSchema(BaseModel):
    invoice_number: Optional[ExtractedFieldSchema]
    invoice_date: Optional[ExtractedFieldSchema]
    vendor_name: Optional[ExtractedFieldSchema]
    vendor_address: Optional[ExtractedFieldSchema]
    total_amount: Optional[ExtractedFieldSchema]
    tax_amount: Optional[ExtractedFieldSchema]
    currency: Optional[ExtractedFieldSchema]
    line_items: List[ExtractedLineItemSchema] = []
    missing_fields: List[str] = []
    overall_confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    raw_text: Optional[str] = None


# -----------------------
# Receipt / Upload schemas
# -----------------------
class ReceiptUploadRequest(BaseModel):
    fileName: str
    mimeType: str
    fileContentBase64: str  # For POC we accept base64 content in JSON endpoints (alternatively multipart upload)


class ReceiptResponse(BaseModel):
    id: str
    fileName: str
    mimeType: str
    fileSize: int
    status: ReceiptStatus
    uploadedBy: Optional[str] = None
    createdAt: Optional[datetime] = None


class BulkUploadItem(BaseModel):
    fileName: str
    status: str
    receiptId: Optional[str] = None
    message: Optional[str] = None


class BulkUploadResponse(BaseModel):
    total: int
    succeeded: int
    failed: int
    items: List[BulkUploadItem] = []


# -----------------------
# Match suggestion schemas
# -----------------------
class MatchSuggestionSchema(BaseModel):
    id: Optional[str]
    po_id: Optional[str]
    poNumber: Optional[str]
    matchScore: Optional[float]
    vendorScore: Optional[float]
    amountScore: Optional[float]
    itemsScore: Optional[float]
    reason: Optional[str]
    missingFields: Optional[str]
    suggestedValues: Optional[str]


# -----------------------
# Invoice schemas
# -----------------------
class InvoiceCreateRequest(BaseModel):
    suggestionId: Optional[str]
    receiptId: Optional[str]
    purchaseOrderId: Optional[str]
    invoiceNumber: Optional[str]
    invoiceDate: Optional[date]
    totalAmount: Optional[float]
    taxAmount: Optional[float]
    currency: Optional[str]
    vendorId: Optional[str]


class InvoiceResponse(BaseModel):
    id: str
    invoiceNumber: Optional[str]
    receiptId: Optional[str]
    purchaseOrderId: Optional[str]
    vendorId: Optional[str]
    invoiceDate: Optional[date]
    totalAmount: Optional[float]
    taxAmount: Optional[float]
    currency: Optional[str]
    status: InvoiceStatus
    matchScore: Optional[float]
    matchType: Optional[MatchType]
    approvedBy: Optional[str]
    approvedAt: Optional[datetime]
    rejectionReason: Optional[str]


# -----------------------
# Utility / status schemas
# -----------------------
class ProcessingStatusResponse(BaseModel):
    status: str
    currentStep: Optional[str]
    progress: Optional[int]


class DashboardStatsResponse(BaseModel):
    totalReceipts: int
    processedToday: int
    pendingApproval: int
    autoApproved: int
    matchAccuracy: Optional[float]


class ActionResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    details: Optional[dict] = None