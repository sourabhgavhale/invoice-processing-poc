/*
  Minimal service placeholder to allow local CDS deployment.

  NOTE: This intentionally avoids referencing the procurement namespace directly
  to eliminate cross-file resolution issues during the local POC deployment.
  Re-introduce full projections and actions when the model/service wiring is
  validated in your target CAP/CDS environment.
*/
service InvoiceProcessingService { }