"""
SQLAlchemy ORM models for the POC.

These ORM models mirror the CDS entities and are intentionally simplified
for the SQLite POC. Use these models in repositories via AsyncSession.
"""

from __future__ import annotations

import uuid
from datetime import datetime, date
from typing import Optional

from sqlalchemy import (
    Column,
    String,
    Integer,
    Date,
    DateTime,
    Numeric,
    Boolean,
    Text,
    ForeignKey,
    LargeBinary,
    Float,
)
from sqlalchemy.orm import relationship
from backend.database.connection import Base


def gen_uuid() -> str:
    return uuid.uuid4().hex


class Vendor(Base):
    __tablename__ = "vendors"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    vendorCode = Column(String(20), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    address = Column(String(500))
    taxID = Column(String(50))
    currency_code = Column(String(3))
    status = Column(String(20))

    createdAt = Column(DateTime, default=datetime.utcnow)
    modifiedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    poNumber = Column(String(20), nullable=False, index=True)
    vendor_id = Column(String(32), ForeignKey("vendors.id"))
    totalAmount = Column(Numeric(15, 2))
    currency_code = Column(String(3))
    status = Column(String(20))

    createdAt = Column(DateTime, default=datetime.utcnow)
    modifiedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    vendor = relationship("Vendor", backref="purchase_orders")
    items = relationship("POItem", back_populates="po", cascade="all, delete-orphan")


class POItem(Base):
    __tablename__ = "po_items"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    po_id = Column(String(32), ForeignKey("purchase_orders.id"))
    lineNumber = Column(Integer)
    description = Column(String(200))
    quantity = Column(Numeric(10, 2))
    unitPrice = Column(Numeric(15, 2))
    totalPrice = Column(Numeric(15, 2))
    materialCode = Column(String(20))

    po = relationship("PurchaseOrder", back_populates="items")


class Receipt(Base):
    __tablename__ = "receipts"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    fileName = Column(String(200))
    mimeType = Column(String(50))
    fileSize = Column(Integer)
    status = Column(String(20))
    uploadedBy = Column(String(100))

    # For POC store base64 or binary reference; field present but often managed in Python layer
    fileContent = Column(LargeBinary)

    createdAt = Column(DateTime, default=datetime.utcnow)
    modifiedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    ocr = relationship("OCRExtractedData", back_populates="receipt", uselist=False, cascade="all, delete-orphan")
    suggestions = relationship("MatchSuggestion", back_populates="receipt", cascade="all, delete-orphan")
    processing_logs = relationship("ProcessingLog", back_populates="receipt", cascade="all, delete-orphan")


class OCRExtractedData(Base):
    __tablename__ = "ocr_data"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    receipt_id = Column(String(32), ForeignKey("receipts.id"))
    invoiceNumber = Column(String(50))
    invoiceDate = Column(Date)
    vendorName = Column(String(200))
    totalAmount = Column(Numeric(15, 2))
    taxAmount = Column(Numeric(15, 2))
    currency = Column(String(3))
    confidence = Column(Float)
    missingFields = Column(String(500))
    rawText = Column(Text)
    isEnriched = Column(Boolean, default=False)

    createdAt = Column(DateTime, default=datetime.utcnow)
    modifiedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    receipt = relationship("Receipt", back_populates="ocr")
    line_items = relationship("ExtractedLineItem", back_populates="ocr", cascade="all, delete-orphan")


class ExtractedLineItem(Base):
    __tablename__ = "extracted_line_items"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    ocr_id = Column(String(32), ForeignKey("ocr_data.id"))
    description = Column(String(200))
    quantity = Column(Numeric(10, 2))
    unitPrice = Column(Numeric(15, 2))
    totalPrice = Column(Numeric(15, 2))
    confidence = Column(Float)

    ocr = relationship("OCRExtractedData", back_populates="line_items")


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    invoiceNumber = Column(String(50))
    receipt_id = Column(String(32), ForeignKey("receipts.id"))
    purchaseOrder_id = Column(String(32), ForeignKey("purchase_orders.id"))
    vendor_id = Column(String(32), ForeignKey("vendors.id"))
    invoiceDate = Column(Date)
    totalAmount = Column(Numeric(15, 2))
    taxAmount = Column(Numeric(15, 2))
    currency = Column(String(3))
    status = Column(String(20))
    matchScore = Column(Float)
    matchType = Column(String(20))
    approvedBy = Column(String(100))
    approvedAt = Column(DateTime)
    rejectionReason = Column(String(500))

    createdAt = Column(DateTime, default=datetime.utcnow)
    modifiedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class MatchSuggestion(Base):
    __tablename__ = "match_suggestions"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    receipt_id = Column(String(32), ForeignKey("receipts.id"))
    suggestedPO_id = Column(String(32), ForeignKey("purchase_orders.id"))
    matchScore = Column(Float)
    matchReason = Column(String(500))
    missingFields = Column(String(500))
    suggestedValues = Column(Text)
    status = Column(String(20))

    receipt = relationship("Receipt", back_populates="suggestions")


class ProcessingLog(Base):
    __tablename__ = "processing_logs"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    receipt_id = Column(String(32), ForeignKey("receipts.id"))
    agentName = Column(String(100))
    action = Column(String(200))
    status = Column(String(20))
    details = Column(Text)
    duration = Column(Integer)

    createdAt = Column(DateTime, default=datetime.utcnow)

    receipt = relationship("Receipt", back_populates="processing_logs")