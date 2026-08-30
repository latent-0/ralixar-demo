from pydantic import BaseModel, Field
from typing import Dict, List, Any, Callable, Optional

class ValidatorRegistry(BaseModel):
    """
    Registry of regular expressions or strict validation rules for 
    country-specific identifiers (e.g. GSTIN, PAN, IEC, SSN).
    """
    tax_id_regex: str = Field(..., description="Regex to validate the primary Tax ID in this jurisdiction")
    importer_exporter_code_regex: str = Field(..., description="Regex for the IEC or equivalent trade identifier")
    custom_validators: Dict[str, str] = Field(default_factory=dict, description="Additional jurisdiction-specific regex rules")

class AdapterRegistry(BaseModel):
    """
    Registry pointing to the integration adapters required by this country.
    """
    customs_submission_adapter: str = Field(..., description="The name of the adapter used to submit declarations (e.g. 'icegate_v2', 'tradenet_v1')")
    payment_rails_adapter: str = Field(..., description="The name of the adapter used to clear duties (e.g. 'e-sanchit_payment')")

class CountryPackManifest(BaseModel):
    """
    The rigid schema for a Jurisdiction Pack.
    Every country must implement this exact manifest to be loaded into the platform.
    """
    jurisdiction_code: str = Field(..., description="ISO Alpha-2 Country Code (e.g., 'IN', 'SG', 'AE')")
    version: str = Field(..., description="Semantic version of the pack (e.g., '1.0.0')")
    
    # Validation Rules
    validators: ValidatorRegistry
    
    # External Integration Pointers
    adapters: AdapterRegistry
    
    # Business Rules Namespace
    dmn_namespaces: List[str] = Field(..., description="The Decision Model Notation namespaces activated by this pack")
    
    # Document Templates
    supported_document_templates: List[str] = Field(..., description="List of template IDs supported (e.g., 'bill_of_entry_form_1')")
    
    locale: str = Field(..., description="Default locale for formatting dates and currency (e.g., 'en-IN')")
    currency_code: str = Field(..., description="Default currency code (e.g., 'INR')")

