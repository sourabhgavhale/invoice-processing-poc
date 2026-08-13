"""
Matching agent for Intelligent Invoice Processing POC.

Implements pure-Python algorithms (no mocks) to score and return top N matching Purchase Orders.

Algorithm:
- vendor_score: fuzzywuzzy token_sort_ratio normalized to 0.0 - 1.0
- amount_score: percent difference rules:
    * exact match -> 1.0
    * within 5% -> 0.95
    * within 10% -> 0.75
    * over 50% -> 0.0
    * linear interpolation between thresholds otherwise
- items_score: TF-IDF vectorizer + cosine similarity between concatenated invoice item descriptions
    * If no items available, fallback to 0.5
- total_score = vendor_score * 0.30 + amount_score * 0.40 + items_score * 0.30
- Returns top 5 matches sorted descending with breakdown and human-readable reason.

Notes:
- Uses scikit-learn and fuzzywuzzy packages specified in requirements.
- All methods are synchronous since CPU-bound; wrapped in async match() for consistency with agents.
"""

from __future__ import annotations

from typing import Any, Dict, List
import math
import logging

from loguru import logger

from fuzzywuzzy import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Configure a lightweight logger
logging.getLogger("fuzzywuzzy").setLevel(logging.WARNING)


class MatchingAgent:
    """
    MatchingAgent exposes an async match() method that scores purchase orders
    against an enriched OCR result and returns suggestions.
    """

    def __init__(self) -> None:
        # Reusable TF-IDF vectorizer - created per request for simplicity
        pass

    async def match(self, ocr_result: Dict[str, Any], purchase_orders: List[Any], top_n: int = 5) -> List[Dict[str, Any]]:
        """
        Match an OCR result against a list of PurchaseOrder ORM objects.

        Args:
            ocr_result: enriched OCR dict from OCR/Enrichment agents
            purchase_orders: list of PurchaseOrder ORM instances (with .vendor, .items etc.)
            top_n: number of top suggestions to return

        Returns:
            List of suggestion dicts including breakdown scores and explanation.
        """
        # Extract invoice-level info
        invoice_vendor = (ocr_result.get("vendor_name") or "") or ""
        invoice_amount = ocr_result.get("total_amount") or 0.0

        # Prepare invoice items text
        invoice_items = ocr_result.get("line_items", []) or []
        invoice_items_texts = []
        for li in invoice_items:
            # li may be dict or object; try keys
            desc = li.get("description") if isinstance(li, dict) else getattr(li, "description", "")
            if desc:
                invoice_items_texts.append(str(desc))
        invoice_items_joined = " ".join(invoice_items_texts) if invoice_items_texts else ""

        # Prepare PO corpus for TF-IDF (list of texts corresponding to each PO)
        po_texts = []
        for po in purchase_orders:
            # gather item descriptions
            try:
                items = getattr(po, "items", []) or []
                item_text = " ".join([str(getattr(i, "description", "") or "") for i in items])
                po_texts.append(item_text or (getattr(po, "poNumber", "") or ""))
            except Exception:
                po_texts.append(getattr(po, "poNumber", "") or "")

        # Compute items_score using TF-IDF cosine similarity (if invoice items present)
        items_scores = []
        if invoice_items_joined and any(po_texts):
            # Vectorize
            try:
                corpus = [invoice_items_joined] + po_texts
                vectorizer = TfidfVectorizer(stop_words="english").fit(corpus)
                vectors = vectorizer.transform(corpus)
                invoice_vec = vectors[0]
                po_vecs = vectors[1:]
                cosine_similarities = cosine_similarity(invoice_vec, po_vecs).flatten()
                items_scores = [float(sim) for sim in cosine_similarities]
            except Exception as e:
                logger.exception("TF-IDF vectorization failed: %s", e)
                # fallback
                items_scores = [0.5 for _ in purchase_orders]
        else:
            # fallback score when no items available
            items_scores = [0.5 for _ in purchase_orders]

        suggestions: List[Dict[str, Any]] = []
        for idx, po in enumerate(purchase_orders):
            try:
                po_vendor = ""
                vendor = getattr(po, "vendor", None)
                if vendor:
                    po_vendor = getattr(vendor, "name", "") or ""
                po_amount = float(getattr(po, "totalAmount", 0.0) or 0.0)

                # vendor_score
                vendor_score_raw = 0.0
                if invoice_vendor and po_vendor:
                    try:
                        vendor_score_raw = fuzz.token_sort_ratio(invoice_vendor, po_vendor) / 100.0
                    except Exception:
                        vendor_score_raw = 0.0
                else:
                    vendor_score_raw = 0.0

                vendor_score = max(0.0, min(1.0, vendor_score_raw))

                # amount_score
                amount_score = self._compute_amount_score(invoice_amount, po_amount)

                # items_score from TF-IDF results
                items_score = items_scores[idx] if idx < len(items_scores) else 0.5
                # normalize items_score to 0.0-1.0 (cosine already in 0-1)
                items_score = max(0.0, min(1.0, float(items_score)))

                # total score weighted
                total_score = vendor_score * 0.30 + amount_score * 0.40 + items_score * 0.30

                reason = self._build_reason(invoice_vendor, po_vendor, invoice_amount, po_amount, vendor_score, amount_score, items_score)

                suggestions.append(
                    {
                        "suggestedPO_id": getattr(po, "id", None),
                        "poNumber": getattr(po, "poNumber", None),
                        "matchScore": round(total_score, 4),
                        "vendorScore": round(vendor_score, 4),
                        "amountScore": round(amount_score, 4),
                        "itemsScore": round(items_score, 4),
                        "reason": reason,
                        "status": "PENDING",
                        "suggestedValues": None,
                    }
                )
            except Exception as e:
                logger.exception("Failed scoring PO: %s", e)
                continue

        # Sort suggestions by matchScore desc and return top_n
        suggestions_sorted = sorted(suggestions, key=lambda x: x["matchScore"], reverse=True)[:top_n]
        return suggestions_sorted

    def _compute_amount_score(self, invoice_amount: float, po_amount: float) -> float:
        """
        Compute amount_score based on percentage difference rules.
        """
        try:
            if po_amount == 0 and invoice_amount == 0:
                return 1.0
            if po_amount == 0:
                return 0.0
            diff = abs(invoice_amount - po_amount)
            pct = diff / po_amount if po_amount else 1.0

            # Exact
            if diff == 0:
                return 1.0
            if pct <= 0.05:
                return 0.95
            if pct <= 0.10:
                return 0.75
            if pct >= 0.50:
                return 0.0
            # interpolate between 0.10 and 0.50 linearly from 0.75 down to 0.0
            if 0.10 < pct < 0.50:
                # map pct 0.10->0.50 to score 0.75->0.0
                t = (pct - 0.10) / (0.40)
                return max(0.0, 0.75 * (1 - t))
            # fallback
            return 0.0
        except Exception:
            return 0.0

    def _build_reason(self, invoice_vendor: str, po_vendor: str, invoice_amount: float, po_amount: float, vendor_score: float, amount_score: float, items_score: float) -> str:
        """
        Build a human readable reason string summarizing scoring.
        """
        parts = []
        parts.append(f"Vendor match: {vendor_score:.2f} (invoice='{invoice_vendor}' vs po='{po_vendor}')")
        parts.append(f"Amount match: {amount_score:.2f} (invoice={invoice_amount} vs po={po_amount})")
        parts.append(f"Items similarity: {items_score:.2f}")
        # overall hint
        if vendor_score > 0.8 and amount_score > 0.9:
            parts.append("Highly likely match (vendor+amount match)")
        elif vendor_score > 0.6 and amount_score > 0.7:
            parts.append("Good candidate (needs review)")
        else:
            parts.append("Low confidence match")
        return "; ".join(parts)