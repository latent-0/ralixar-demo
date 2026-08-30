from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.sanction import CountryEmbargoRule

# High-Risk Country Baseline Reference
DEFAULT_COUNTRY_EMBARGO_PROFILES: Dict[str, Dict[str, Any]] = {
    "CU": {
        "country_name": "Cuba",
        "embargo_type": "COMPREHENSIVE",
        "risk_score": 95,
        "restricted_hs_chapters": ["*"],
        "requires_end_user_certificate": True,
        "description": "US OFAC Comprehensive Embargo and Trade Blockade."
    },
    "IR": {
        "country_name": "Iran",
        "embargo_type": "COMPREHENSIVE",
        "risk_score": 98,
        "restricted_hs_chapters": ["*"],
        "requires_end_user_certificate": True,
        "description": "UN / US / EU Comprehensive Sanctions and Non-Proliferation Embargo."
    },
    "KP": {
        "country_name": "North Korea (DPRK)",
        "embargo_type": "COMPREHENSIVE",
        "risk_score": 100,
        "restricted_hs_chapters": ["*"],
        "requires_end_user_certificate": True,
        "description": "UN Security Council Total Arms and Commercial Trade Embargo."
    },
    "SY": {
        "country_name": "Syria",
        "embargo_type": "COMPREHENSIVE",
        "risk_score": 95,
        "restricted_hs_chapters": ["*"],
        "requires_end_user_certificate": True,
        "description": "US Caesar Act and EU Sectoral & Comprehensive Restrictions."
    },
    "RU": {
        "country_name": "Russian Federation",
        "embargo_type": "SECTORAL",
        "risk_score": 85,
        "restricted_hs_chapters": ["27", "28", "84", "85", "88", "90", "93"],
        "requires_end_user_certificate": True,
        "description": "Extensive Sectoral Sanctions on Energy, Advanced Electronics, Aerospace and Dual-Use Goods."
    },
    "BY": {
        "country_name": "Belarus",
        "embargo_type": "SECTORAL",
        "risk_score": 80,
        "restricted_hs_chapters": ["28", "84", "85", "88", "93"],
        "requires_end_user_certificate": True,
        "description": "EU/US Sanctions targeting state-owned enterprises and military end-uses."
    }
}


class CountryEmbargoEvaluator:
    """
    Evaluates Country-Risk, Comprehensive & Sectoral Embargoes, and Restricted HS Chapters (E4-S5).
    """

    @classmethod
    def evaluate_country_and_goods(
        cls,
        country_code: str,
        hs_codes: Optional[List[str]] = None,
        db_rule: Optional[CountryEmbargoRule] = None
    ) -> Dict[str, Any]:
        cc = country_code.strip().upper()
        hs_codes = hs_codes or []

        # Use DB rule if present, else fallback to default profile
        if db_rule:
            embargo_type = db_rule.embargo_type
            risk_score = db_rule.risk_score
            restricted_chapters = db_rule.restricted_hs_chapters or []
            requires_euc = db_rule.requires_end_user_certificate
            country_name = db_rule.country_name
            description = db_rule.description
        elif cc in DEFAULT_COUNTRY_EMBARGO_PROFILES:
            profile = DEFAULT_COUNTRY_EMBARGO_PROFILES[cc]
            embargo_type = profile["embargo_type"]
            risk_score = profile["risk_score"]
            restricted_chapters = profile["restricted_hs_chapters"]
            requires_euc = profile["requires_end_user_certificate"]
            country_name = profile["country_name"]
            description = profile["description"]
        else:
            embargo_type = "NONE"
            risk_score = 10
            restricted_chapters = []
            requires_euc = False
            country_name = cc
            description = "Standard international trade jurisdiction."

        is_blocked = False
        block_reasons = []

        if embargo_type == "COMPREHENSIVE":
            is_blocked = True
            block_reasons.append(f"Destination/Origin country '{country_name}' ({cc}) is subject to a COMPREHENSIVE international trade embargo.")

        # Check restricted HS chapters
        restricted_goods_detected = []
        for hs in hs_codes:
            clean_hs = hs.replace(".", "").strip()
            chapter = clean_hs[:2] if len(clean_hs) >= 2 else clean_hs
            if "*" in restricted_chapters or chapter in restricted_chapters:
                restricted_goods_detected.append(hs)

        if restricted_goods_detected:
            if embargo_type in ["COMPREHENSIVE", "SECTORAL"]:
                is_blocked = True
                block_reasons.append(
                    f"Restricted HS Chapter items detected for {cc}: {', '.join(restricted_goods_detected)} under sectoral trade sanctions."
                )

        status = "PROHIBITED" if is_blocked else ("REQUIRES_LICENSE_OR_EUC" if requires_euc else "PERMITTED")

        return {
            "country_code": cc,
            "country_name": country_name,
            "embargo_type": embargo_type,
            "risk_score": risk_score,
            "is_transaction_blocked": is_blocked,
            "requires_end_user_certificate": requires_euc,
            "restricted_hs_items_detected": restricted_goods_detected,
            "evaluation_status": status,
            "block_reasons": block_reasons,
            "description": description
        }
