"""
OCR Agent for Intelligent Invoice Processing POC.

Provides:
- OCRAgent.extract(receipt_id) -> Dict with extracted fields and confidence

Modes:
- MOCK mode (USE_MOCK_OCR=True): returns realistic fake OCR results with variable
  confidence, simulated missing fields, and 1-2s artificial delay.
- REAL mode: basic Tesseract pipeline placeholder using pytesseract + OpenCV preprocessing.
  For the POC, REAL mode will attempt to run if dependencies are present; otherwise
  it will raise a clear error. Production should improve preprocessing and fallbacks.

Notes:
- Designed to work with and without OpenAI.
- All methods are async and use await for delays or IO.
- TODO: Add multi-page PDF handling and image preprocessing tuning.
"""

from __future__ import annotations

import asyncio
import random
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from loguru import logger

from backend.config import get_settings
from backend.database.repositories.receipt_repo import ReceiptRepository

settings = get_settings()


class OCRAgent:
    """
    OCR agent supporting mock and real extraction.
    """

    def __init__(self, use_mock: bool = True) -> None:
        self.use_mock = use_mock
        self.receipt_repo = ReceiptRepository()

    async def extract(self, receipt_id: str) -> Dict[str, Any]:
        """
        Extract structured OCR data for the given receipt_id.

        Returns a dict with keys:
        - invoice_number, invoice_date, vendor_name, vendor_address,
          total_amount, tax_amount, currency, line_items (list), missing_fields (list),
          overall_confidence, raw_text, is_enriched (bool)
        """
        if self.use_mock or settings.USE_MOCK_OCR:
            return await self._mock_extract(receipt_id)
        else:
            return await self._real_extract(receipt_id)

    async def _mock_extract(self, receipt_id: str) -> Dict[str, Any]:
        """
        Simulate realistic OCR extraction with random confidence and occasionally missing fields.
        """
        # Artificial processing delay
        await asyncio.sleep(random.uniform(1.0, 2.0))

        # Simulate different invoice patterns
        invoice_prefixes = ["INV", "IN", "R", "RCPT", "2026"]
        vendors = [
            ("Acme Supplies Ltd.", "123 Acme Road, Springfield"),
            ("Global IT Solutions", "88 Tech Park, Metropolis"),
            ("PaperWorks Co.", "45 Station Ave, Smalltown"),
            ("Northwind Traders", "1 Market St, Seattle"),
            ("Contoso Ltd.", "500 Corporate Blvd, Redmond"),
        ]
        vendor_choice = random.choice(vendors)
        vendor_name, vendor_address = vendor_choice

        invoice_number = f"{random.choice(invoice_prefixes)}-{random.randint(1000,99999)}"
        # Random invoice date within last 90 days
        invoice_date = (datetime.utcnow().date()).isoformat()

        # Amounts
        total_amount = round(random.uniform(100.0, 50000.0), 2)
        # Tax between 0% and 18%
        tax_amount = round(total_amount * random.choice([0.0, 0.05, 0.12, 0.18]), 2)
        currency = random.choice(["USD", "EUR", "INR", "GBP", "AUD"])

        # Line items: 1-4 items
        num_items = random.choice([1, 2, 3])
        line_items: List[Dict[str, Any]] = []
        descriptions = ["Office Supplies", "Laptop", "Consulting Services", "Paper Reams", "Network Switch"]
        remaining = total_amount
        for i in range(num_items):
            if i == num_items - 1:
                li_total = round(remaining, 2)
            else:
                li_total = round(random.uniform(10.0, remaining / (num_items - i) * 0.9), 2)
                remaining -= li_total
            qty = round(random.uniform(1, 10), 2)
            unit_price = round(li_total / max(qty, 1), 2)
            line_items.append(
                {
                    "description": random.choice(descriptions),
                    "quantity": qty,
                    "unitPrice": unit_price,
                    "totalPrice": li_total,
                    "confidence": round(random.uniform(0.6, 0.99), 2),
                }
            )

        # Overall confidence and possible missing fields
        overall_confidence = round(random.uniform(0.5, 0.99), 2)
        missing_fields = []
        # Randomly drop vendor_address or invoice_date for realism
        if random.random() < 0.15:
            missing_fields.append("vendor_address")
            vendor_address = ""
        if random.random() < 0.1:
            missing_fields.append("invoice_date")
            invoice_date = None
        if random.random() < 0.05:
            missing_fields.append("invoice_number")
            invoice_number = None

        raw_text = f"Invoice {invoice_number} from {vendor_name} amount {total_amount} {currency}"

        result = {
            "invoice_number": invoice_number,
            "invoice_date": invoice_date,
            "vendor_name": vendor_name,
            "vendor_address": vendor_address,
            "total_amount": total_amount,
            "tax_amount": tax_amount,
            "currency": currency,
            "overall_confidence": overall_confidence,
            "missing_fields": missing_fields,
            "raw_text": raw_text,
            "line_items": line_items,
            "is_enriched": False,
        }
        logger.debug("Mock OCR result for receipt=%s: %s", receipt_id, result)
        return result

    async def _real_extract(self, receipt_id: str) -> Dict[str, Any]:
        """
        Real OCR implementation using pytesseract.

        Steps:
        - Fetch receipt from DB
        - If PDF convert first page to image (requires pdf2image)
        - Apply OpenCV preprocessing (grayscale, thresholding)
        - Run pytesseract
        - Run lightweight parsing heuristics to extract invoice fields
        """
        # Lazy imports to avoid heavy deps when mock mode is used
        try:
            import pytesseract
            from PIL import Image
            import io
            import cv2
            import numpy as np
        except Exception as e:
            logger.error("Real OCR dependencies missing: %s", e)
            raise RuntimeError("Real OCR mode requires pytesseract, Pillow, OpenCV. Install dependencies or enable mock mode.") from e

        # Retrieve receipt binary
        receipt = await self.receipt_repo.get_by_id(receipt_id)
        if receipt is None:
            raise ValueError(f"Receipt {receipt_id} not found")

        if not receipt.fileContent:
            raise ValueError("Receipt has no file content to OCR")

        # Attempt to open as image
        try:
            image = Image.open(io.BytesIO(receipt.fileContent))
            img_array = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        except Exception:
            # If not image, try to handle PDF to image (pdf2image)
            try:
                from pdf2image import convert_from_bytes

                pages = convert_from_bytes(receipt.fileContent, first_page=1, last_page=1)
                image = pages[0]
                img_array = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            except Exception as e:
                logger.exception("Failed to load receipt content for OCR: %s", e)
                raise RuntimeError("Unsupported file type for real OCR") from e

        # Preprocessing - convert to grayscale and apply adaptive threshold
        gray = cv2.cvtColor(img_array, cv2.COLOR_BGR2GRAY)
        gray = cv2.medianBlur(gray, 3)
        _, th = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        ocr_text = pytesseract.image_to_string(th)
        logger.debug("Tesseract raw text length=%d", len(ocr_text or ""))

        # Very lightweight parsing heuristics
        invoice_number = None
        invoice_date = None
        vendor_name = None
        total_amount = None
        tax_amount = None
        currency = None

        lines = [l.strip() for l in (ocr_text or "").splitlines() if l.strip()]
        for line in lines:
            l = line.lower()
            # invoice number
            if "invoice" in l and any(ch.isdigit() for ch in l):
                invoice_number = line.split()[-1]
            # date heuristics
            if any(token in l for token in ["date", "/", "-"]) and any(ch.isdigit() for ch in l):
                # crude attempt to extract first date-like token
                tokens = line.replace(":", " ").split()
                for t in tokens:
                    if any(c.isdigit() for c in t) and ("/" in t or "-" in t):
                        invoice_date = t
                        break
            # amount heuristics
            if any(k in l for k in ["total", "amount", "balance"]) and any(ch.isdigit() for ch in l):
                # extract last token that contains a digit and possibly dot/comma
                toks = [t.replace(",", "") for t in line.split() if any(c.isdigit() for c in t)]
                if toks:
                    try:
                        total_amount = float(toks[-1])
                    except Exception:
                        pass
            # currency
            if any(c in l for c in ["usd", "eur", "inr", "gbp", "$", "€", "₹"]):
                if "usd" in l or "$" in l:
                    currency = "USD"
                elif "eur" in l or "€" in l:
                    currency = "EUR"
                elif "inr" in l or "₹" in l:
                    currency = "INR"
                elif "gbp" in l or "£" in l:
                    currency = "GBP"

            # vendor name heuristics: assume first non-empty line could be vendor header
            if vendor_name is None and len(line) > 3 and line.isalpha():
                vendor_name = line

        # Fallbacks
        overall_confidence = 0.6
        missing_fields = []
        if invoice_number is None:
            missing_fields.append("invoice_number")
        if invoice_date is None:
            missing_fields.append("invoice_date")
        if total_amount is None:
            missing_fields.append("total_amount")
        if currency is None:
            currency = "USD"  # default

        # Compose structured result (line items detection omitted for brevity)
        result = {
            "invoice_number": invoice_number,
            "invoice_date": invoice_date,
            "vendor_name": vendor_name,
            "vendor_address": None,
            "total_amount": total_amount,
            "tax_amount": tax_amount,
            "currency": currency,
            "overall_confidence": overall_confidence,
            "missing_fields": missing_fields,
            "raw_text": ocr_text,
            "line_items": [],
            "is_enriched": False,
        }
        return result