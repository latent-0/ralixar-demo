from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, UUID4


class CanonicalParty(BaseModel):
    name: str = Field(..., description="Company or Individual Name")
    address: str = Field(..., description="Physical Registered Address")
    country: str = Field(..., description="Country Name / ISO Code")
    tax_id: Optional[str] = Field(None, description="GSTIN / VAT / EIN / Tax Registration No")
    iec_code: Optional[str] = Field(None, description="Import Export Code (IEC)")
    email: Optional[str] = None
    phone: Optional[str] = None


class CanonicalLineItem(BaseModel):
    item_no: int = Field(1, description="Sequential line index")
    product_code: Optional[str] = Field(None, description="Product Code / Item SKU / Part Number")
    hs_code: str = Field(..., description="6 to 10-digit Harmonized System Tariff Code")
    description: str = Field(..., description="Full commercial product description")
    quantity: float = Field(..., gt=0, description="Product quantity")
    unit: str = Field("PCS", description="Unit of measurement (KGS, PCS, UNITS, MT)")
    unit_price: float = Field(..., gt=0, description="Unit Price")
    total_price: float = Field(..., gt=0, description="Line Total Amount")
    packages_count: Optional[int] = Field(None, description="Number of cartons/boxes")
    package_type: Optional[str] = Field("CARTONS", description="CARTONS, PALLETS, DRUMS, BAGS")
    gross_weight: Optional[float] = Field(None, description="Gross Weight in KG")
    net_weight: Optional[float] = Field(None, description="Net Weight in KG")


class InvoiceGenerationRequest(BaseModel):
    shipment_id: Optional[UUID4] = None
    invoice_number: Optional[str] = Field(None, description="Leave null for auto-series generation (e.g. INV-2026-0001)")
    invoice_date: Optional[str] = Field(None, description="YYYY-MM-DD or defaults to today")
    currency: str = Field("USD", description="Currency (USD, EUR, INR, GBP, AED)")
    incoterms: str = Field("FOB", description="Incoterms 2020 (FOB, CIF, CFR, DAP, EXW, DDP)")
    exporter: CanonicalParty
    importer: CanonicalParty
    notify_party: Optional[CanonicalParty] = None
    port_of_loading: str = Field(..., description="POL e.g. Nhava Sheva (INNSA)")
    port_of_discharge: str = Field(..., description="POD e.g. Hamburg (DEHAM)")
    vessel_name: Optional[str] = None
    voyage_no: Optional[str] = None
    payment_terms: Optional[str] = None
    bank_name: Optional[str] = None
    bank_account_no: Optional[str] = None
    bank_swift_code: Optional[str] = None
    line_items: List[CanonicalLineItem]
    remarks: Optional[str] = None
    authorized_signatory: Optional[str] = None


class PackingListGenerationRequest(BaseModel):
    shipment_id: Optional[UUID4] = None
    packing_list_number: Optional[str] = None
    invoice_reference: str = Field(..., description="Related Commercial Invoice No")
    packing_date: Optional[str] = None
    exporter: CanonicalParty
    importer: CanonicalParty
    port_of_loading: str
    port_of_discharge: str
    container_number: Optional[str] = None
    seal_number: Optional[str] = None
    line_items: List[CanonicalLineItem]
    total_packages: Optional[int] = None
    total_gross_weight: Optional[float] = None
    total_net_weight: Optional[float] = None
    authorized_signatory: Optional[str] = None


class COOGenerationRequest(BaseModel):
    shipment_id: Optional[UUID4] = None
    coo_number: Optional[str] = None
    invoice_number: str
    invoice_date: str
    country_of_origin: str = Field("India", description="Country of Origin")
    country_of_destination: str = Field("United States", description="Destination Country")
    exporter: CanonicalParty
    importer: CanonicalParty
    transport_details: Optional[str] = None
    chamber_of_commerce_name: Optional[str] = None
    line_items: List[CanonicalLineItem]
    authorized_signatory: Optional[str] = None


class DeliveryOrderGenerationRequest(BaseModel):
    shipment_id: Optional[UUID4] = None
    delivery_order_number: Optional[str] = None
    bl_number: str = Field(..., description="Ocean Bill of Lading Reference No")
    carrier_name: Optional[str] = None
    vessel_name: Optional[str] = None
    voyage_no: Optional[str] = None
    port_of_discharge: str = Field(..., description="Port of Discharge")
    consignee: CanonicalParty
    container_numbers: List[str] = Field(default_factory=list)
    cargo_description: Optional[str] = None
    valid_until_date: Optional[str] = None
    terminal_location: Optional[str] = None
    authorized_signatory: Optional[str] = None


class AnnexureGenerationRequest(BaseModel):
    shipment_id: Optional[UUID4] = None
    annexure_title: str = Field("CUSTOMS EXPORT DECLARATION ANNEXURE")
    invoice_number: str
    customs_station: Optional[str] = None
    exporter: CanonicalParty
    declaration_text: Optional[str] = Field("We declare that the particulars given above are true and correct.")
    details: Dict[str, Any] = Field(default_factory=dict)
    authorized_signatory: Optional[str] = None


class GeneratedDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    document_id: UUID4
    shipment_id: Optional[UUID4] = None
    document_number: str
    document_type_id: str
    file_name: str
    file_path: str
    file_size: int
    content_hash: str
    total_amount: Optional[float] = None
    currency: Optional[str] = None
    download_url: str
    created_at: datetime
