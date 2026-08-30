import time
import uuid
import hashlib
import json
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.user import User
from app.models.sanction import ScreeningRecord, ScreeningCase, TenantScreeningConfig
from app.sanctions.repository import SanctionsRepository
from app.sanctions.engine.matcher import SanctionsMatcher
from app.sanctions.engine.transliteration import TransliterationEngine
from app.sanctions.engine.ranker import LearnToRankCaseAssister
from app.sanctions.engine.graph_traversal import BeneficialOwnershipGraph
from app.sanctions.rules.embargo_rules import CountryEmbargoEvaluator
from app.sanctions.rules.end_use import EndUseCertificateEvaluator
from app.sanctions.schemas import (
    PartyScreenRequest,
    ScreeningResultResponse,
    MatchDetailSchema,
    TransactionScreenRequest,
    TransactionScreenResponse,
    TenantScreeningConfigSchema,
    TenantScreeningConfigUpdate,
    DispositionCreateRequest,
    DispositionResponseSchema,
    BulkDispositionRequest,
    DeltaRescreenResponse,
    OwnershipLinkCreate,
    OwnershipGraphResponse,
    EmbargoEvaluateRequest,
    EndUseQuestionnaireCreate,
    EndUseQuestionnaireResponse,
)
from app.core.audit import log_audit_event


class SanctionsService:

    # =========================================================================
    # 1. Real-Time Party & Transaction Screening (E4-S1)
    # =========================================================================

    @classmethod
    def screen_single_party(
        cls, db: Session, req: PartyScreenRequest, current_user: User, screening_type: str = "INTERACTIVE"
    ) -> ScreeningResultResponse:
        tenant_id = current_user.tenant_id
        org_id = current_user.organization_id

        # 1. Get Tenant Config
        config = SanctionsRepository.get_or_create_tenant_config(db, tenant_id)
        weights = {
            "fuzzy": 0.40,
            "phonetic": 0.35 if config.enable_phonetic else 0.0,
            "token": 0.25 if config.enable_token_embeddings else 0.0,
        }

        # 2. Fetch Active Watchlist Entries
        active_entries = SanctionsRepository.get_active_watchlist_entries(db)
        list_versions = SanctionsRepository.get_list_versions_snapshot(db)

        matches_found: List[MatchDetailSchema] = []
        highest_score = 0.0
        is_hard_hit_detected = False
        primary_matched_entry_id = None
        cases_opened = []

        q_name_norm = TransliterationEngine.normalize_to_latin(req.party_name)

        # 3. Match against all active entries and aliases
        for entry in active_entries:
            # Check if this specific pair is suppressed for this tenant
            if SanctionsRepository.is_suppressed(db, tenant_id, q_name_norm, entry.entry_id):
                continue

            entry_identifiers = entry.identifiers or {}
            target_tax = entry_identifiers.get("tax_id") or entry_identifiers.get("registration")

            # Check primary name
            match_res = SanctionsMatcher.match_party(
                query_name=req.party_name,
                target_name=entry.primary_name,
                query_tax_id=req.tax_id,
                target_tax_id=target_tax,
                query_country=req.country_code,
                target_country=entry.country_code,
                weights=weights,
            )

            # Also check aliases if primary didn't hard-hit
            if not match_res["is_hard_hit"] and entry.aliases:
                for alias in entry.aliases:
                    alias_match = SanctionsMatcher.match_party(
                        query_name=req.party_name,
                        target_name=alias.alias_name,
                        query_country=req.country_code,
                        target_country=entry.country_code,
                        weights=weights,
                    )
                    if alias_match["overall_score"] > match_res["overall_score"]:
                        match_res = alias_match
                        match_res["matched_name"] = f"{entry.primary_name} (a.k.a. {alias.alias_name})"

            score = match_res["overall_score"]
            is_hit = match_res["is_hard_hit"] or score >= config.fuzzy_match_threshold

            if is_hit:
                if score > highest_score:
                    highest_score = score
                    primary_matched_entry_id = entry.entry_id
                if match_res["is_hard_hit"]:
                    is_hard_hit_detected = True

                list_code = entry.watchlist.list_code if entry.watchlist else "UNKNOWN_LIST"
                matches_found.append(
                    MatchDetailSchema(
                        matched_entry_id=str(entry.entry_id),
                        matched_name=match_res["matched_name"],
                        list_code=list_code,
                        entity_type=entry.entity_type,
                        programs=entry.programs or [],
                        overall_score=score,
                        match_tier=match_res["match_tier"],
                        exact_score=match_res["exact_score"],
                        fuzzy_score=match_res["fuzzy_score"],
                        phonetic_score=match_res["phonetic_score"],
                        token_score=match_res["token_score"],
                        is_hard_hit=match_res["is_hard_hit"],
                        nationality=entry.nationality,
                        country_code=entry.country_code,
                        identifiers=entry.identifiers or {},
                        remarks=entry.remarks,
                    )
                )

        # 4. Determine Verdict and Hold Status
        if is_hard_hit_detected:
            overall_status = "HARD_HIT"
            hold_status = "ACTIVE_HOLD"
        elif highest_score >= config.auto_hold_threshold:
            overall_status = "POTENTIAL_MATCH"
            hold_status = "ACTIVE_HOLD"
        else:
            overall_status = "CLEAN"
            hold_status = "NO_HOLD"

        # 5. Generate Cryptographic Certificate Hash
        timestamp_str = datetime.now(timezone.utc).isoformat()
        cert_payload = f"{tenant_id}|{req.party_name}|{overall_status}|{list_versions}|{timestamp_str}"
        cert_hash = hashlib.sha256(cert_payload.encode("utf-8")).hexdigest()

        # 6. Save Screening Record
        record = SanctionsRepository.create_screening_record(
            db=db,
            tenant_id=tenant_id,
            organization_id=org_id,
            party_name=req.party_name,
            party_type=req.party_type,
            country_code=req.country_code,
            tax_id=req.tax_id,
            duns_number=req.duns_number,
            shipment_id=req.shipment_id,
            document_id=req.document_id,
            screening_type=screening_type,
            overall_status=overall_status,
            hold_status=hold_status,
            highest_match_score=highest_score,
            match_count=len(matches_found),
            matched_entity_id=primary_matched_entry_id,
            list_versions_snapshot=list_versions,
            certificate_hash=cert_hash,
            details={"matches": [m.model_dump() for m in matches_found]},
            screened_by=current_user.user_id,
        )

        # 7. Open Adjudication Cases if on Hold
        if hold_status == "ACTIVE_HOLD" and matches_found:
            for match in matches_found:
                matched_uuid = uuid.UUID(match.matched_entry_id)
                rank_info = LearnToRankCaseAssister.calculate_priority(
                    match_score=match.overall_score,
                    programs=match.programs,
                )
                sla_due = datetime.now(timezone.utc) + timedelta(hours=config.sla_hours_escalation)
                case = SanctionsRepository.create_case(
                    db=db,
                    tenant_id=tenant_id,
                    screening_id=record.screening_id,
                    matched_entry_id=matched_uuid,
                    matched_entity_name=match.matched_name,
                    match_score=match.overall_score,
                    match_reasons=match.model_dump(),
                    case_priority=rank_info["priority_label"],
                    sla_due_at=sla_due,
                )
                cases_opened.append(case.case_number)

        # 8. Record Immutable Audit Log
        log_audit_event(
            db=db,
            tenant_id=tenant_id,
            user_id=current_user.user_id,
            module_name="sanctions",
            action=f"SANCTIONS_SCREENED_{overall_status}",
            entity_name="screening_record",
            entity_id=record.screening_id,
        )

        return ScreeningResultResponse(
            screening_id=record.screening_id,
            party_name=record.party_name,
            party_type=record.party_type,
            country_code=record.country_code,
            tax_id=record.tax_id,
            shipment_id=record.shipment_id,
            document_id=record.document_id,
            screening_type=record.screening_type,
            overall_status=record.overall_status,
            hold_status=record.hold_status,
            highest_match_score=record.highest_match_score,
            match_count=record.match_count,
            matched_entity_id=record.matched_entity_id,
            list_versions_snapshot=record.list_versions_snapshot,
            certificate_hash=record.certificate_hash,
            created_at=record.created_at,
            matches=matches_found,
            cases_opened=cases_opened,
        )

    @classmethod
    def screen_transaction(
        cls, db: Session, req: TransactionScreenRequest, current_user: User
    ) -> TransactionScreenResponse:
        results = []
        has_hold = False
        clean_cnt = 0
        potential_cnt = 0
        hard_hit_cnt = 0

        # 1. Screen all counterparties
        for p_req in req.parties:
            if req.shipment_id:
                p_req.shipment_id = req.shipment_id
            if req.document_id:
                p_req.document_id = req.document_id

            res = cls.screen_single_party(db, p_req, current_user, screening_type="TRANSACTION")
            results.append(res)

            if res.hold_status == "ACTIVE_HOLD":
                has_hold = True

            if res.overall_status == "HARD_HIT":
                hard_hit_cnt += 1
            elif res.overall_status == "POTENTIAL_MATCH":
                potential_cnt += 1
            else:
                clean_cnt += 1

        # 2. Check Country Embargo
        embargo_eval = None
        if req.destination_country:
            db_rule = SanctionsRepository.get_country_embargo_rule(db, current_user.tenant_id, req.destination_country)
            embargo_eval = CountryEmbargoEvaluator.evaluate_country_and_goods(
                country_code=req.destination_country,
                hs_codes=req.hs_codes,
                db_rule=db_rule,
            )
            if embargo_eval["is_transaction_blocked"]:
                has_hold = True

        overall_hold = "ACTIVE_HOLD" if has_hold else "NO_HOLD"

        # 3. Record Audit Log
        log_audit_event(
            db=db,
            tenant_id=current_user.tenant_id,
            user_id=current_user.user_id,
            module_name="sanctions",
            action="TRANSACTION_SCREENING_COMPLETED",
            entity_name="shipment",
            entity_id=req.shipment_id or uuid.uuid4(),
        )

        return TransactionScreenResponse(
            shipment_id=req.shipment_id,
            overall_hold_status=overall_hold,
            total_parties_screened=len(req.parties),
            clean_count=clean_cnt,
            potential_hit_count=potential_cnt,
            hard_hit_count=hard_hit_cnt,
            embargo_check=embargo_eval,
            results=results,
        )

    # =========================================================================
    # 2. Continuous Re-Screening & Delta Engine (E4-S2)
    # =========================================================================

    @classmethod
    def run_delta_rescreening(
        cls, db: Session, list_code: str, since_version: str, current_user: User
    ) -> DeltaRescreenResponse:
        start_time = time.time()
        tenant_id = current_user.tenant_id

        # Query recent unique parties screened by this tenant
        recent_records = (
            db.query(ScreeningRecord)
            .filter(ScreeningRecord.tenant_id == tenant_id)
            .order_by(ScreeningRecord.created_at.desc())
            .limit(100)
            .all()
        )

        unique_parties: Dict[str, ScreeningRecord] = {}
        for r in recent_records:
            if r.party_name not in unique_parties:
                unique_parties[r.party_name] = r

        new_hits = 0
        cases_opened_count = 0
        holds_placed = 0
        clean_count = 0

        for name, rec in unique_parties.items():
            p_req = PartyScreenRequest(
                party_name=rec.party_name,
                party_type=rec.party_type,
                country_code=rec.country_code,
                tax_id=rec.tax_id,
                shipment_id=rec.shipment_id,
            )
            res = cls.screen_single_party(db, p_req, current_user, screening_type="BATCH_DELTA")
            if res.hold_status == "ACTIVE_HOLD":
                new_hits += 1
                holds_placed += 1
                cases_opened_count += len(res.cases_opened)
            else:
                clean_count += 1

        elapsed = round((time.time() - start_time) * 1000, 2)

        log_audit_event(
            db=db,
            tenant_id=tenant_id,
            user_id=current_user.user_id,
            module_name="sanctions",
            action="DELTA_RESCREENING_COMPLETED",
            entity_name="tenant",
            entity_id=tenant_id,
        )

        return DeltaRescreenResponse(
            list_code=list_code,
            version=since_version,
            total_parties_screened=len(unique_parties),
            clean_count=clean_count,
            new_hits_detected=new_hits,
            cases_opened=cases_opened_count,
            holds_placed_count=holds_placed,
            execution_time_ms=elapsed,
        )

    # =========================================================================
    # 3. Adjudication & Case Management (E4-S3)
    # =========================================================================

    @classmethod
    def get_cases_queue(
        cls, db: Session, current_user: User, status: Optional[str] = None, priority: Optional[str] = None, skip: int = 0, limit: int = 50
    ) -> List[ScreeningCase]:
        return SanctionsRepository.list_cases(
            db=db, tenant_id=current_user.tenant_id, status=status, priority=priority, skip=skip, limit=limit
        )

    @classmethod
    def get_case_detail(cls, db: Session, case_id: uuid.UUID, current_user: User) -> ScreeningCase:
        case = SanctionsRepository.get_case_by_id(db, case_id, current_user.tenant_id)
        if not case:
            raise HTTPException(status_code=404, detail="Adjudication case not found")
        return case

    @classmethod
    def disposition_case(
        cls, db: Session, case_id: uuid.UUID, req: DispositionCreateRequest, current_user: User
    ) -> DispositionResponseSchema:
        case = cls.get_case_detail(db, case_id, current_user)
        tenant_id = current_user.tenant_id
        user_id = current_user.user_id

        disp_type = req.disposition_type.upper()
        hold_action = req.hold_action_taken.upper() if req.hold_action_taken else "RELEASE_HOLD"

        if disp_type == "FALSE_POSITIVE":
            hold_action = "RELEASE_HOLD"
            # Create suppression rule so future screens on this party against this entry do not re-alert
            q_norm = TransliterationEngine.normalize_to_latin(case.matched_entity_name)
            SanctionsRepository.create_suppression_rule(
                db=db,
                tenant_id=tenant_id,
                party_name_normalized=q_norm,
                matched_entry_id=case.matched_entry_id,
                reason=req.disposition_reason,
                user_id=user_id,
            )
            # Release hold on linked screening record
            if case.screening:
                case.screening.hold_status = "RELEASED"
                case.screening.overall_status = "VERIFIED_CLEAN"
        elif disp_type == "TRUE_MATCH":
            hold_action = "BLOCK_TRANSACTION"
            if case.screening:
                case.screening.hold_status = "ACTIVE_HOLD"
                case.screening.overall_status = "CONFIRMED_SANCTIONS_MATCH"
        elif disp_type == "ESCALATED":
            hold_action = "MAINTAIN_HOLD"
            case.case_status = "ESCALATED"

        if disp_type in ["TRUE_MATCH", "FALSE_POSITIVE"]:
            case.case_status = "ADJUDICATED"

        # Record disposition
        disp = SanctionsRepository.create_disposition(
            db=db,
            case_id=case_id,
            tenant_id=tenant_id,
            disposition_type=disp_type,
            disposition_reason=req.disposition_reason,
            hold_action_taken=hold_action,
            user_id=user_id,
        )

        db.commit()

        log_audit_event(
            db=db,
            tenant_id=tenant_id,
            user_id=user_id,
            module_name="sanctions",
            action=f"CASE_DISPOSITION_{disp_type}",
            entity_name="screening_case",
            entity_id=case_id,
        )

        return DispositionResponseSchema(
            disposition_id=disp.disposition_id,
            case_id=disp.case_id,
            disposition_type=disp.disposition_type,
            disposition_reason=disp.disposition_reason,
            hold_action_taken=disp.hold_action_taken,
            adjudicated_by=disp.adjudicated_by,
            adjudicated_at=disp.adjudicated_at,
        )

    @classmethod
    def bulk_disposition(
        cls, db: Session, req: BulkDispositionRequest, current_user: User
    ) -> Dict[str, Any]:
        dispositioned_count = 0
        for cid in req.case_ids:
            try:
                single_req = DispositionCreateRequest(
                    disposition_type=req.disposition_type,
                    disposition_reason=req.disposition_reason,
                )
                cls.disposition_case(db, cid, single_req, current_user)
                dispositioned_count += 1
            except Exception:
                continue

        return {
            "status": "COMPLETED",
            "total_requested": len(req.case_ids),
            "dispositioned_count": dispositioned_count,
            "disposition_type": req.disposition_type,
        }

    # =========================================================================
    # 4. Beneficial Ownership & 50%-Rule (E4-S4)
    # =========================================================================

    @classmethod
    def add_ownership_link(
        cls, db: Session, req: OwnershipLinkCreate, current_user: User
    ) -> Dict[str, Any]:
        link = SanctionsRepository.create_ownership_link(
            db=db,
            tenant_id=current_user.tenant_id,
            parent=req.parent_entity_name,
            child=req.child_entity_name,
            percentage=req.ownership_percentage,
            is_parent_sanctioned=req.is_parent_sanctioned,
            source=req.source,
            is_verified=req.is_verified,
        )
        return {
            "ownership_id": str(link.ownership_id),
            "parent": link.parent_entity_name,
            "child": link.child_entity_name,
            "percentage": link.ownership_percentage,
            "is_parent_sanctioned": link.is_parent_sanctioned,
            "status": "CREATED",
        }

    @classmethod
    def evaluate_beneficial_ownership(
        cls, db: Session, target_entity: str, current_user: User
    ) -> OwnershipGraphResponse:
        links = SanctionsRepository.get_tenant_ownership_links(db, current_user.tenant_id)
        graph = BeneficialOwnershipGraph()

        # Populate graph edges
        for l in links:
            graph.add_edge(l.parent_entity_name, l.child_entity_name, l.ownership_percentage, l.is_verified)
            if l.is_parent_sanctioned:
                graph.mark_sanctioned(l.parent_entity_name, program="OFAC-SDN")

        res = graph.compute_cumulative_ownership(target_entity)

        return OwnershipGraphResponse(
            target_entity=res["target_entity"],
            total_sanctioned_ownership_pct=res["total_sanctioned_ownership_pct"],
            is_blocked_by_50_percent_rule=res["is_blocked_by_50_percent_rule"],
            status=res["status"],
            has_unverified_branch=res["has_unverified_branch"],
            contributing_sanctioned_parties=res["contributing_sanctioned_parties"],
            ownership_paths=res["ownership_paths"],
            rule_reference=res["rule_reference"],
        )

    # =========================================================================
    # 5. Embargoes & End-Use Questionnaires (E4-S5)
    # =========================================================================

    @classmethod
    def evaluate_embargo(
        cls, db: Session, req: EmbargoEvaluateRequest, current_user: User
    ) -> Dict[str, Any]:
        db_rule = SanctionsRepository.get_country_embargo_rule(db, current_user.tenant_id, req.country_code)
        return CountryEmbargoEvaluator.evaluate_country_and_goods(
            country_code=req.country_code,
            hs_codes=req.hs_codes,
            db_rule=db_rule,
        )

    @classmethod
    def submit_end_use_questionnaire(
        cls, db: Session, req: EndUseQuestionnaireCreate, current_user: User
    ) -> EndUseQuestionnaireResponse:
        eval_res = EndUseCertificateEvaluator.evaluate_questionnaire(
            party_name=req.party_name,
            end_user_category=req.end_user_category,
            military_end_use=req.military_end_use,
            wmd_nuclear_application=req.wmd_nuclear_application,
            valid_until=req.valid_until,
            intended_use_description=req.intended_use_description,
        )

        q = SanctionsRepository.create_end_use_questionnaire(
            db=db,
            tenant_id=current_user.tenant_id,
            party_name=req.party_name,
            shipment_id=req.shipment_id,
            form_version=req.form_version,
            end_user_category=req.end_user_category,
            military_end_use=req.military_end_use,
            wmd_nuclear_application=req.wmd_nuclear_application,
            intended_use_description=req.intended_use_description,
            status=eval_res["compliance_status"],
            valid_until=req.valid_until,
            submitted_by=current_user.user_id,
        )

        log_audit_event(
            db=db,
            tenant_id=current_user.tenant_id,
            user_id=current_user.user_id,
            module_name="sanctions",
            action="END_USE_QUESTIONNAIRE_SUBMITTED",
            entity_name="end_use_questionnaire",
            entity_id=q.questionnaire_id,
        )

        return EndUseQuestionnaireResponse(
            questionnaire_id=q.questionnaire_id,
            party_name=q.party_name,
            shipment_id=q.shipment_id,
            end_user_category=q.end_user_category,
            military_end_use=q.military_end_use,
            wmd_nuclear_application=q.wmd_nuclear_application,
            status=q.status,
            valid_until=q.valid_until,
            created_at=q.created_at,
        )
