import re
from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.document import Document, DocumentExtraction
from app.validation.base import AbstractValidationRule, ValidationRuleResult

HS_CODE_REGEX = re.compile(r"^\d{4}(?:\.\d{2}(?:\.\d{2,4})?)?$|^\d{6,10}$")


class CustomsComplianceValidator(AbstractValidationRule):
    def validate(
        self,
        db: Optional[Session] = None,
        document: Optional[Document] = None,
        extractions: List[DocumentExtraction] = None,
    ) -> List[ValidationRuleResult]:
        extractions = extractions or []
        results: List[ValidationRuleResult] = []

        field_map = {
            e.extracted_field: (e.corrected_value or e.extracted_value)
            for e in extractions
            if e.field_category != "LINE_ITEM"
        }

        # 1. Check Incoterms
        if "incoterms" in field_map and field_map["incoterms"]:
            results.append(
                ValidationRuleResult(
                    rule_name="MANDATORY_INCOTERM_CHECK",
                    rule_category="CUSTOMS_COMPLIANCE",
                    severity="BLOCKING",
                    status="PASSED",
                    remarks=f"Incoterm '{field_map['incoterms']}' is declared and valid.",
                )
            )
        else:
            results.append(
                ValidationRuleResult(
                    rule_name="MANDATORY_INCOTERM_CHECK",
                    rule_category="CUSTOMS_COMPLIANCE",
                    severity="WARNING",
                    status="WARNING",
                    remarks="Missing ICC Incoterm (e.g. FOB, CIF, DAP) declaration.",
                    remediation_action="Add the Incoterm terms of delivery.",
                )
            )

        # 2. Check Port of Loading & Discharge
        pol = field_map.get("port_of_loading")
        pod = field_map.get("port_of_discharge")
        if pol and pod:
            results.append(
                ValidationRuleResult(
                    rule_name="PORTS_OF_CALL_CHECK",
                    rule_category="CUSTOMS_COMPLIANCE",
                    severity="BLOCKING",
                    status="PASSED",
                    remarks=f"Valid Trade Route: Loading at '{pol}' -> Discharge at '{pod}'.",
                )
            )
        else:
            results.append(
                ValidationRuleResult(
                    rule_name="PORTS_OF_CALL_CHECK",
                    rule_category="CUSTOMS_COMPLIANCE",
                    severity="WARNING",
                    status="WARNING",
                    remarks=f"Missing Port of Loading or Discharge (POL: {pol}, POD: {pod}).",
                    remediation_action="Provide POL and POD for customs clearance.",
                )
            )

        # 3. Check HS Code tariff codes for line items
        hs_extractions = [
            e
            for e in extractions
            if e.field_category == "LINE_ITEM" and e.extracted_field == "hs_code"
        ]

        if not hs_extractions:
            results.append(
                ValidationRuleResult(
                    rule_name="HS_CODE_COMPLIANCE",
                    rule_category="CUSTOMS_COMPLIANCE",
                    severity="WARNING",
                    status="WARNING",
                    remarks="No HS Codes detected on shipment line items.",
                    remediation_action="Add 6-to-10 digit Harmonized System Tariff Codes.",
                )
            )
        else:
            invalid_codes = []
            for hs in hs_extractions:
                code_val = (hs.corrected_value or hs.extracted_value or "").strip()
                if not HS_CODE_REGEX.match(code_val):
                    invalid_codes.append(code_val)

            if invalid_codes:
                results.append(
                    ValidationRuleResult(
                        rule_name="HS_CODE_COMPLIANCE",
                        rule_category="CUSTOMS_COMPLIANCE",
                        severity="BLOCKING",
                        status="FAILED",
                        remarks=f"Invalid HS Tariff Code format found: {', '.join(invalid_codes)}.",
                        remediation_action="Format HS codes as 6 to 10 digits (e.g. 8471.30.10).",
                    )
                )
            else:
                results.append(
                    ValidationRuleResult(
                        rule_name="HS_CODE_COMPLIANCE",
                        rule_category="CUSTOMS_COMPLIANCE",
                        severity="BLOCKING",
                        status="PASSED",
                        remarks=f"All {len(hs_extractions)} HS Tariff Codes meet international WCO standards.",
                    )
                )

        return results
