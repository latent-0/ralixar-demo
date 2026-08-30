from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.document import Document, DocumentExtraction
from app.validation.base import AbstractValidationRule, ValidationRuleResult


class MathIntegrityValidator(AbstractValidationRule):
    def validate(
        self,
        db: Optional[Session] = None,
        document: Optional[Document] = None,
        extractions: List[DocumentExtraction] = None,
    ) -> List[ValidationRuleResult]:
        extractions = extractions or []
        results: List[ValidationRuleResult] = []

        # Find total amount in header extractions
        total_amount_ext = next(
            (
                e
                for e in extractions
                if e.field_category in ("HEADER", "FINANCIAL") and e.extracted_field in ("total_amount", "grand_total")
            ),
            None,
        )

        # Collect line totals
        line_totals = [
            float(e.corrected_value or e.extracted_value or 0.0)
            for e in extractions
            if e.field_category == "LINE_ITEM" and e.extracted_field == "line_total"
        ]

        if not total_amount_ext or not total_amount_ext.extracted_value:
            results.append(
                ValidationRuleResult(
                    rule_name="TOTAL_AMOUNT_PRESENT",
                    rule_category="FINANCIAL_MATH",
                    severity="BLOCKING",
                    status="FAILED",
                    remarks="Invoice is missing a declared Total Amount field.",
                    remediation_action="Manually enter the total amount in extraction review.",
                )
            )
            return results

        try:
            clean_tot_str = (
                (total_amount_ext.corrected_value or total_amount_ext.extracted_value)
                .replace(",", "")
                .strip()
            )
            declared_total = float(clean_tot_str)
        except ValueError:
            results.append(
                ValidationRuleResult(
                    rule_name="TOTAL_AMOUNT_PARSING",
                    rule_category="FINANCIAL_MATH",
                    severity="BLOCKING",
                    status="FAILED",
                    remarks=f"Could not parse numeric total amount from '{total_amount_ext.extracted_value}'.",
                    remediation_action="Correct the total amount value.",
                )
            )
            return results

        if not line_totals:
            results.append(
                ValidationRuleResult(
                    rule_name="LINE_ITEMS_PRESENT",
                    rule_category="FINANCIAL_MATH",
                    severity="WARNING",
                    status="WARNING",
                    remarks="No line item totals were found to cross-verify invoice sum.",
                    remediation_action="Ensure product line items are extracted from the document.",
                )
            )
            return results

        calculated_sum = sum(line_totals)
        
        freight_val = 0.0
        insurance_val = 0.0
        for e in extractions:
            val_str = (e.corrected_value or e.extracted_value or "").replace(",", "").strip()
            try:
                if e.extracted_field == "freight" and val_str:
                    freight_val = float(val_str)
                elif e.extracted_field == "insurance" and val_str:
                    insurance_val = float(val_str)
            except ValueError:
                pass

        delta_direct = abs(calculated_sum - declared_total)
        delta_with_charges = abs((calculated_sum + freight_val + insurance_val) - declared_total)
        
        delta = min(delta_direct, delta_with_charges)

        if delta < 0.05:
            results.append(
                ValidationRuleResult(
                    rule_name="LINE_ITEMS_SUM_INTEGRITY",
                    rule_category="FINANCIAL_MATH",
                    severity="BLOCKING",
                    status="PASSED",
                    remarks=f"Math Check Passed: Sum of line items ({calculated_sum:.2f}) plus charges equals Total Amount ({declared_total:.2f}).",
                )
            )
        else:
            results.append(
                ValidationRuleResult(
                    rule_name="LINE_ITEMS_SUM_INTEGRITY",
                    rule_category="FINANCIAL_MATH",
                    severity="BLOCKING",
                    status="FAILED",
                    remarks=f"Financial Discrepancy: Sum of line items ({calculated_sum:.2f}) does NOT match declared Total Amount ({declared_total:.2f}). Delta = {delta:.2f}.",
                    remediation_action="Review individual item prices and quantities for data entry error.",
                )
            )

        return results
