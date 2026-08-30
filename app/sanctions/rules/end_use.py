from typing import Dict, Any, Optional
from datetime import datetime, timezone


class EndUseCertificateEvaluator:
    """
    Evaluates End-Use / End-User Questionnaires (EUU / Form EU-01) for SCOMET & Dual-Use compliance (E4-S5).
    """

    @staticmethod
    def evaluate_questionnaire(
        party_name: str,
        end_user_category: str,
        military_end_use: bool,
        wmd_nuclear_application: bool,
        valid_until: Optional[datetime] = None,
        intended_use_description: Optional[str] = None
    ) -> Dict[str, Any]:
        flags = []
        is_compliant = True
        status = "APPROVED"

        # Check WMD / Nuclear proliferation
        if wmd_nuclear_application:
            is_compliant = False
            status = "REJECTED"
            flags.append("PROHIBITED: Transaction involves nuclear/chemical/biological weapons or missile technology proliferation.")

        # Check military end-use restrictions
        if military_end_use:
            flags.append("FLAGGED: Military End-Use declared. Requires Specific Export Authorization from DGFT/BIS Licensing Authority.")
            status = "REQUIRES_GOVERNMENT_LICENSE"

        # Check expiration date
        now = datetime.now(timezone.utc)
        if valid_until and valid_until.replace(tzinfo=timezone.utc if valid_until.tzinfo is None else valid_until.tzinfo) < now:
            is_compliant = False
            status = "EXPIRED"
            flags.append(f"EXPIRED: End-Use Certificate expired on {valid_until.isoformat()}. Re-solicitation required.")

        # Check description
        if not intended_use_description or len(intended_use_description.strip()) < 10:
            flags.append("INCOMPLETE: Detailed statement of intended end-use is mandatory.")
            if is_compliant:
                status = "PENDING_CLARIFICATION"

        return {
            "party_name": party_name,
            "end_user_category": end_user_category,
            "is_compliant": is_compliant,
            "compliance_status": status,
            "requires_export_license": military_end_use,
            "compliance_flags": flags
        }
