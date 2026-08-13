namespace procurement;

using { cuid, managed } from '@sap/cds/common';

@title: 'Procurement / Invoice Processing CDS Schema'
@description: 'Core data model for the Intelligent Invoice Processing POC'

entity Vendor : cuid, managed {
  vendorCode    : String(20)  @title: 'Vendor Code';
  name          : String(200) @title: 'Vendor Name';
  address       : String(500);
  taxID         : String(50);
  currency      : String(3);
  status        : String(20);
}

entity PurchaseOrder : cuid, managed {
  poNumber      : String(20)  @title: 'PO Number';
  vendor        : Association to Vendor;
  totalAmount   : Decimal(15,2) @title: 'Total Amount';
  currency      : String(3);
  status        : String(20);
  items         : Composition of many POItem on items.po = $self;
}

entity POItem : cuid, managed {
  po            : Association to PurchaseOrder;
  lineNumber    : Integer;
  description   : String(200);
  quantity      : Decimal(10,2);
  unitPrice     : Decimal(15,2);
  totalPrice    : Decimal(15,2);
  materialCode  : String(20);
}

entity Receipt : cuid, managed {
  fileName      : String(200);
  mimeType      : String(50);
  fileSize      : Integer;
  status        : String(20);
  uploadedBy    : String(100);

  // For POC keep file content handled by backend (marked as persistence skip)
  fileContent   : LargeBinary @cds.persistence.skip;

  ocrData       : Composition of one OCRExtractedData on ocrData.receipt = $self;
}

entity OCRExtractedData : cuid, managed {
  receipt       : Association to Receipt;
  invoiceNumber : String(50);
  invoiceDate   : Date;
  vendorName    : String(200);
  totalAmount   : Decimal(15,2);
  taxAmount     : Decimal(15,2);
  currency      : String(3);
  confidence    : Decimal(5,2);
  missingFields : String(500);
  rawText       : LargeString;
  isEnriched    : Boolean default false;
  lineItems     : Composition of many ExtractedLineItem on lineItems.ocrData = $self;
}

entity ExtractedLineItem : cuid, managed {
  ocrData       : Association to OCRExtractedData;
  description   : String(200);
  quantity      : Decimal(10,2);
  unitPrice     : Decimal(15,2);
  totalPrice    : Decimal(15,2);
  confidence    : Decimal(5,2);
}

entity Invoice : cuid, managed {
  invoiceNumber : String(50);
  receipt       : Association to Receipt;
  purchaseOrder : Association to PurchaseOrder;
  vendor        : Association to Vendor;
  invoiceDate   : Date;
  totalAmount   : Decimal(15,2);
  taxAmount     : Decimal(15,2);
  currency      : String(3);
  status        : String(20);
  matchScore    : Decimal(5,2);
  matchType     : String(20);
  approvedBy    : String(100);
  approvedAt    : DateTime;
  rejectionReason : String(500);
}

entity MatchSuggestion : cuid, managed {
  receipt        : Association to Receipt;
  suggestedPO    : Association to PurchaseOrder;
  matchScore     : Decimal(5,2);
  matchReason    : String(500);
  missingFields  : String(500);
  suggestedValues: LargeString;
  status         : String(20);
}

entity ProcessingLog : cuid, managed {
  receipt    : Association to Receipt;
  agentName  : String(100);
  action     : String(200);
  status     : String(20);
  details    : LargeString;
  duration   : Integer;
}