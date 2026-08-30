from app.packs.schemas import CountryPackManifest, ValidatorRegistry, AdapterRegistry
from app.packs.registry import pack_registry

# The declarative definition of the India v0 Country Pack
india_pack_v0 = CountryPackManifest(
    jurisdiction_code="IN",
    version="0.1.0-MVP",
    
    validators=ValidatorRegistry(
        # Standard Indian GSTIN Regex (15 characters, strict format)
        tax_id_regex=r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$",
        # Indian Importer Exporter Code (IEC) Regex (10 alphanumeric)
        importer_exporter_code_regex=r"^[A-Z0-9]{10}$",
        custom_validators={
            "PAN": r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$"
        }
    ),
    
    adapters=AdapterRegistry(
        customs_submission_adapter="icegate_v1",
        payment_rails_adapter="e_sanchit_payment_gateway"
    ),
    
    dmn_namespaces=[
        "http://ralixar.com/dmn/india/customs_valuation",
        "http://ralixar.com/dmn/india/hs_code_restrictions"
    ],
    
    supported_document_templates=[
        "bill_of_entry_home_consumption",
        "shipping_bill_export"
    ],
    
    locale="en-IN",
    currency_code="INR"
)

# Register the pack when this module is imported
pack_registry.register_pack(india_pack_v0)
