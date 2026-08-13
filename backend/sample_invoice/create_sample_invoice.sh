#!/bin/sh
# create_sample_invoice.sh (fixed)
# Decodes an embedded base64 PDF using python3 to ensure cross-platform compatibility.
#
# Usage:
#   cd /Users/I574377/Desktop/invoice-processing-poc
#   sh backend/sample_invoice/create_sample_invoice.sh
#
# This version always uses python3 for decoding (more reliable than system base64
# which differs between platforms). It writes backend/sample_invoice/sample_invoice.pdf.

OUT_DIR="backend/sample_invoice"
OUT_BASE="$OUT_DIR/sample_invoice.pdf"

mkdir -p "$OUT_DIR"

if command -v python3 >/dev/null 2>&1; then
  python3 - "$OUT_BASE" <<'PY'
import sys, base64, pathlib
out = sys.argv[1]
b = """JVBERi0xLjQKJcKlwrHDqwoKMSAwIG9iago8PC9UeXBlL0NhdGFsb2cvUGFnZXMgMiAwIFI+PgplbmRvYmoK
MiAwIG9iago8PC9UeXBlL1BhZ2VzL0tpZHNbMyAwIFJdL0NvdW50IDE+PgplbmRvYmoKMyAwIG9iago8PC9U
eXBlL1BhZ2UvUGFyZW50IDIgMCBSL01lZGlhQm94WzAgMCA1OTAgNzIwXS9SZXNvdXJjZXMgPDwvRm9udCA8
PC9GMSA0IDAgUj4+Pi9Db250ZW50cyA1IDAgUj4+CmVuZG9iago0IDAgb2JqCjw8L1R5cGUvRm9udC9TdWJ0
eXBlL1R5cGUxL0Jhc2VGb250L0hlbHZldGljYS9FbmNvZGluZy9XaW5BbnNpRW5jb2Rpbmc+PgplbmRvYmoK
NSAwIG9iago8PC9MZW5ndGggNDY+PnN0cmVhbQpCVCAvRjEgMTIgVGYgMTAgMTAwIFRkIChTYW1wbGUgSW52
b2ljZSkgVGoKVCBUQwovQ29sdW1ucyA0LCAwIFRkCihSZW1pdHMpIFRqCkVUCmVuZHN0cmVhbQplbmRvYmoK
eHJlZgowIDYKMDAwMDAwMDAwMCA2NTUzNSBmIAowMDAwMDAwMDY3IDAwMDAwIG4gCjAwMDAwMDAxMzIgMDAw
MDAgbiAKMDAwMDAwMDE5NSAwMDAwMCBuIAowMDAwMDAwMzA5IDAwMDAwIG4gCjAwMDAwMDA0MzcgMDAwMDAg
biAKdHJhaWxlcgo8PC9TaXplIDYvUm9vdCAxIDAgUi9JRCBbPDg0ZTI3M2IzMDM5YzQxNWM5YjQ5ZTk0M2Yz
Njg4MjA1Pj0gPGRlOTBjZjIxY2E0MTI5N2E1ZTI4MTRkZTFjZTQ1N2RkPj4+CnN0YXJ0eHJlZgoxNTAKJSVF
T0YK"""
data = base64.b64decode(b)
p = pathlib.Path(out)
p.write_bytes(data)
print("Created sample PDF:", str(p))
PY
else
  echo "python3 not found. Please install python3 to generate the sample PDF."
  exit 1
fi

echo ""
echo "You can now upload the generated PDF from the UI (Select Files -> Upload Selected)."
echo "Path: $OUT_BASE"