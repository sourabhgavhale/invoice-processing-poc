"""
Enrichment agent for Intelligent Invoice Processing POC.

Responsibilities:
- Fill missing OCR fields using available data (vendor master, PO history)
- Provide source information about which fields were enriched
- Support MOCK and REAL modes (REAL mode currently uses DB lookups + simple heuristics)

Notes:
- For POC, REAL mode queries open Purchase Orders to infer vendor if missing.
- Uses async functions and logs actions.
- TODO: Integrate external knowledge (GPT, historical patterns, spaCy NER) for production-grade enrichment.
"""

from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional
from loguru import logger

from backend.config import get_settings
from backend.database.repositories.po_repo import PORepository

settings = get_settings()


class EnrichmentAgent:
    """
    Enrichment agent with mock and real behaviors.

    Public:
    - enrich(ocr_result) -> enriched_result
    """

    def __init__(self, use_mock: bool = True) -> None:
        self.use_mock = use_mock
        self.po_repo = PORepository()

    async def enrich(self, ocr_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enrich OCR result by filling missing fields when possible.

        Returns a new dict containing enriched values and metadata:
        - is_enriched: bool
        - enrichment_sources: dict[field] = source description
        """
        if self.use_mock or settings.USE_MOCK_AI:
            return await self._mock_enrich(ocr_result)
        else:
            return await self._real_enrich(ocr_result)

    async def _mock_enrich(self, ocr_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Simulate enrichment: fill missing vendor name/address using simple heuristics.
        """
        await asyncio.sleep(0.5)  # small artificial latency

        enriched = dict(ocr_result)
        enriched.setdefault("is_enriched", False)
        enriched.setdefault("enrichment_sources", {})

        missing = enriched.get("missing_fields", []) or []
        # If vendor missing, try to use an open PO vendor (mock)
        if "vendor_name" in missing or not enriched.get("vendor_name"):
            try:
                open_pos = await self.po_repo.get_all_open()
                if open_pos:
                    # pick the first PO vendor as plausible enrichment
                    po = open_pos[0]
                    vendor_name = getattr(po, "vendor").name if getattr(po, "vendor", None) else None
                    if vendor_name:
                        enriched["vendor_name"] = vendor_name
                        enriched["enrichment_sources"]["vendor_name"] = "mock:vendor_from_open_po"
                        enriched["is_enriched"] = True
                        if "vendor_name" in missing:
                            missing.remove("vendor_name")
            except Exception:
                logger.exception("Mock enrichment failed to fetch open POs")

        # If currency missing, try to infer from vendor or default to USD
        if (not enriched.get("currency") or "currency" in missing):
            enriched["currency"] = enriched.get("currency") or "USD"
            enriched["enrichment_sources"]["currency"] = "mock:default_USD"
            enriched["is_enriched"] = True
            if "currency" in missing:
                missing = [m for m in missing if m != "currency"]

        enriched["missing_fields"] = missing
        return enriched

    async def _real_enrich(self, ocr_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Real enrichment: use DB lookups and simple heuristics.

        Steps:
        - If vendor_name missing, search POs by vendor fragments
        - Use historical averages for tax if missing (not implemented in depth here)
        - Use simple rules to infer currency from vendor or amounts
        """
        enriched = dict(ocr_result)
        enriched.setdefault("is_enriched", False)
        enriched.setdefault("enrichment_sources", {})
        missing = enriched.get("missing_fields", []) or []

        # If vendor missing, try to find candidate vendor from open POs by matching invoice text
        if "vendor_name" in missing or not enriched.get("vendor_name"):
            try:
                open_pos = await self.po_repo.get_all_open()
                # naive heuristic: if invoice raw_text contains vendor fragment, search by that token
                raw = (enriched.get("raw_text") or "").lower()
                candidate = None
                if raw:
                    for po in open_pos:
                        v = getattr(po, "vendor", None)
                        vname = getattr(v, "name", "") if v else ""
                        if vname and vname.lower() in raw:
                            candidate = vname
                            break
                # fallback to first open PO vendor
                if not candidate and open_pos:
                    v = getattr(open_pos[0], "vendor", None)
                    candidate = getattr(v, "name", None) if v else None
                if candidate:
                    enriched["vendor_name"] = candidate
                    enriched["enrichment_sources"]["vendor_name"] = "db:matched_open_po_vendor"
                    enriched["is_enriched"] = True
                    if "vendor_name" in missing:
                        missing.remove("vendor_name")
            except Exception:
                logger.exception("Real enrichment failed to query open POs")

        # Infer currency if missing
        if (not enriched.get("currency") or "currency" in missing):
            # attempt to infer from vendor or default
            if enriched.get("vendor_name") and enriched.get("vendor_name").lower().endswith("ltd"):
                enriched["currency"] = enriched.get("currency") or "USD"
                enriched["enrichment_sources"]["currency"] = "heuristic:vendor_suffix"
            else:
                enriched["currency"] = enriched.get("currency") or "USD"
                enriched["enrichment_sources"]["currency"] = enriched["enrichment_sources"].get("currency", "default:USD")
            enriched["is_enriched"] = True
            if "currency" in missing:
                missing = [m for m in missing if m != "currency"]

        # TODO: use historical invoice patterns and GPT-4 reasoning for advanced enrichment

        enriched["missing_fields"] = missing
        return enriched