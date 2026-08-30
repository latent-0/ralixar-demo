import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, desc

from app.models.sanction import (
    SanctionsList,
    SanctionsEntry,
    SanctionsAlias,
    TenantScreeningConfig,
    ScreeningRecord,
    ScreeningCase,
    ScreeningDisposition,
    SuppressionRule,
    EntityOwnership,
    CountryEmbargoRule,
    EndUseQuestionnaire,
)


class SanctionsRepository:

    # =========================================================================
    # 1. Tenant Screening Configuration
    # =========================================================================

    @staticmethod
    def get_or_create_tenant_config(db: Session, tenant_id: uuid.UUID) -> TenantScreeningConfig:
        config = (
            db.query(TenantScreeningConfig)
            .filter(TenantScreeningConfig.tenant_id == tenant_id)
            .first()
        )
        if not config:
            config = TenantScreeningConfig(
                config_id=uuid.uuid4(),
                tenant_id=tenant_id,
                exact_match_threshold=1.0,
                fuzzy_match_threshold=0.85,
                phonetic_match_threshold=0.80,
                token_match_threshold=0.80,
                auto_hold_threshold=0.85,
                enable_phonetic=True,
                enable_transliteration=True,
                enable_token_embeddings=True,
                enable_50_percent_rule=True,
                sla_hours_warning=24,
                sla_hours_escalation=48,
            )
            db.add(config)
            db.commit()
            db.refresh(config)
        return config

    @staticmethod
    def update_tenant_config(
        db: Session, config: TenantScreeningConfig, updates: Dict[str, Any]
    ) -> TenantScreeningConfig:
        for k, v in updates.items():
            if v is not None and hasattr(config, k):
                setattr(config, k, v)
        config.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(config)
        return config

    # =========================================================================
    # 2. Watchlist Queries
    # =========================================================================

    @staticmethod
    def get_active_watchlist_entries(db: Session) -> List[SanctionsEntry]:
        return (
            db.query(SanctionsEntry)
            .join(SanctionsList, SanctionsEntry.list_id == SanctionsList.list_id)
            .filter(
                SanctionsEntry.is_active == True,
                SanctionsList.is_active == True,
            )
            .options(joinedload(SanctionsEntry.aliases), joinedload(SanctionsEntry.watchlist))
            .all()
        )

    @staticmethod
    def get_entry_by_id(db: Session, entry_id: uuid.UUID) -> Optional[SanctionsEntry]:
        return (
            db.query(SanctionsEntry)
            .options(joinedload(SanctionsEntry.aliases), joinedload(SanctionsEntry.watchlist))
            .filter(SanctionsEntry.entry_id == entry_id)
            .first()
        )

    @staticmethod
    def get_list_versions_snapshot(db: Session) -> Dict[str, str]:
        lists = db.query(SanctionsList).filter(SanctionsList.is_active == True).all()
        return {s.list_code: s.version for s in lists}

    # =========================================================================
    # 3. Screening Records
    # =========================================================================

    @staticmethod
    def create_screening_record(
        db: Session,
        tenant_id: uuid.UUID,
        organization_id: uuid.UUID,
        party_name: str,
        party_type: str,
        country_code: Optional[str],
        tax_id: Optional[str],
        duns_number: Optional[str],
        shipment_id: Optional[uuid.UUID],
        document_id: Optional[uuid.UUID],
        screening_type: str,
        overall_status: str,
        hold_status: str,
        highest_match_score: float,
        match_count: int,
        matched_entity_id: Optional[uuid.UUID],
        list_versions_snapshot: Dict[str, str],
        certificate_hash: str,
        details: Dict[str, Any],
        screened_by: Optional[uuid.UUID],
    ) -> ScreeningRecord:
        record = ScreeningRecord(
            screening_id=uuid.uuid4(),
            tenant_id=tenant_id,
            organization_id=organization_id,
            party_name=party_name,
            party_type=party_type,
            country_code=country_code,
            tax_id=tax_id,
            duns_number=duns_number,
            shipment_id=shipment_id,
            document_id=document_id,
            screening_type=screening_type,
            overall_status=overall_status,
            hold_status=hold_status,
            highest_match_score=highest_match_score,
            match_count=match_count,
            matched_entity_id=matched_entity_id,
            list_versions_snapshot=list_versions_snapshot,
            certificate_hash=certificate_hash,
            details=details,
            screened_by=screened_by,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    @staticmethod
    def get_screening_record(
        db: Session, screening_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> Optional[ScreeningRecord]:
        return (
            db.query(ScreeningRecord)
            .filter(
                ScreeningRecord.screening_id == screening_id,
                ScreeningRecord.tenant_id == tenant_id,
            )
            .first()
        )

    # =========================================================================
    # 4. Cases & Adjudication
    # =========================================================================

    @staticmethod
    def get_next_case_number(db: Session) -> str:
        count = db.query(func.count(ScreeningCase.case_id)).scalar() or 0
        year = datetime.now().year
        return f"CASE-{year}-{count + 1:05d}"

    @staticmethod
    def create_case(
        db: Session,
        tenant_id: uuid.UUID,
        screening_id: uuid.UUID,
        matched_entry_id: uuid.UUID,
        matched_entity_name: str,
        match_score: float,
        match_reasons: Dict[str, Any],
        case_priority: str,
        sla_due_at: Optional[datetime] = None,
        assigned_to: Optional[uuid.UUID] = None,
    ) -> ScreeningCase:
        case_num = SanctionsRepository.get_next_case_number(db)
        case = ScreeningCase(
            case_id=uuid.uuid4(),
            case_number=case_num,
            tenant_id=tenant_id,
            screening_id=screening_id,
            matched_entry_id=matched_entry_id,
            matched_entity_name=matched_entity_name,
            match_score=match_score,
            match_reasons=match_reasons,
            case_priority=case_priority,
            case_status="OPEN",
            sla_due_at=sla_due_at,
            assigned_to=assigned_to,
        )
        db.add(case)
        db.commit()
        db.refresh(case)
        return case

    @staticmethod
    def get_case_by_id(
        db: Session, case_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> Optional[ScreeningCase]:
        return (
            db.query(ScreeningCase)
            .options(
                joinedload(ScreeningCase.screening),
                joinedload(ScreeningCase.matched_entry),
                joinedload(ScreeningCase.dispositions),
            )
            .filter(
                ScreeningCase.case_id == case_id,
                ScreeningCase.tenant_id == tenant_id,
            )
            .first()
        )

    @staticmethod
    def list_cases(
        db: Session,
        tenant_id: uuid.UUID,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[ScreeningCase]:
        q = db.query(ScreeningCase).filter(ScreeningCase.tenant_id == tenant_id)
        if status:
            q = q.filter(ScreeningCase.case_status == status.upper())
        if priority:
            q = q.filter(ScreeningCase.case_priority == priority.upper())
        return q.order_by(desc(ScreeningCase.created_at)).offset(skip).limit(limit).all()

    @staticmethod
    def create_disposition(
        db: Session,
        case_id: uuid.UUID,
        tenant_id: uuid.UUID,
        disposition_type: str,
        disposition_reason: str,
        hold_action_taken: str,
        user_id: Optional[uuid.UUID],
    ) -> ScreeningDisposition:
        disp = ScreeningDisposition(
            disposition_id=uuid.uuid4(),
            case_id=case_id,
            tenant_id=tenant_id,
            disposition_type=disposition_type.upper(),
            disposition_reason=disposition_reason,
            hold_action_taken=hold_action_taken.upper(),
            adjudicated_by=user_id,
            adjudicated_at=datetime.now(timezone.utc),
        )
        db.add(disp)
        db.commit()
        db.refresh(disp)
        return disp

    # =========================================================================
    # 5. Suppression Rules
    # =========================================================================

    @staticmethod
    def is_suppressed(
        db: Session, tenant_id: uuid.UUID, party_name_normalized: str, matched_entry_id: uuid.UUID
    ) -> bool:
        rule = (
            db.query(SuppressionRule)
            .filter(
                SuppressionRule.tenant_id == tenant_id,
                SuppressionRule.party_name_normalized == party_name_normalized,
                SuppressionRule.matched_entry_id == matched_entry_id,
                SuppressionRule.is_active == True,
            )
            .first()
        )
        return rule is not None

    @staticmethod
    def create_suppression_rule(
        db: Session,
        tenant_id: uuid.UUID,
        party_name_normalized: str,
        matched_entry_id: uuid.UUID,
        reason: str,
        user_id: Optional[uuid.UUID],
    ) -> SuppressionRule:
        rule = (
            db.query(SuppressionRule)
            .filter(
                SuppressionRule.tenant_id == tenant_id,
                SuppressionRule.party_name_normalized == party_name_normalized,
                SuppressionRule.matched_entry_id == matched_entry_id,
            )
            .first()
        )
        if not rule:
            rule = SuppressionRule(
                rule_id=uuid.uuid4(),
                tenant_id=tenant_id,
                party_name_normalized=party_name_normalized,
                matched_entry_id=matched_entry_id,
                reason=reason,
                created_by=user_id,
                is_active=True,
            )
            db.add(rule)
        else:
            rule.is_active = True
            rule.reason = reason
        db.commit()
        db.refresh(rule)
        return rule

    @staticmethod
    def list_suppression_rules(
        db: Session, tenant_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> List[SuppressionRule]:
        return (
            db.query(SuppressionRule)
            .filter(SuppressionRule.tenant_id == tenant_id)
            .order_by(desc(SuppressionRule.created_at))
            .offset(skip)
            .limit(limit)
            .all()
        )

    # =========================================================================
    # 6. Beneficial Ownership (E4-S4)
    # =========================================================================

    @staticmethod
    def create_ownership_link(
        db: Session,
        tenant_id: uuid.UUID,
        parent: str,
        child: str,
        percentage: float,
        is_parent_sanctioned: bool = False,
        source: str = "CORPORATE_REGISTRY",
        is_verified: bool = True,
    ) -> EntityOwnership:
        link = EntityOwnership(
            ownership_id=uuid.uuid4(),
            tenant_id=tenant_id,
            parent_entity_name=parent.strip().upper(),
            child_entity_name=child.strip().upper(),
            ownership_percentage=percentage,
            is_parent_sanctioned=is_parent_sanctioned,
            source=source,
            is_verified=is_verified,
        )
        db.add(link)
        db.commit()
        db.refresh(link)
        return link

    @staticmethod
    def get_tenant_ownership_links(
        db: Session, tenant_id: uuid.UUID
    ) -> List[EntityOwnership]:
        return db.query(EntityOwnership).filter(EntityOwnership.tenant_id == tenant_id).all()

    # =========================================================================
    # 7. Country Embargo & End-Use Questionnaire (E4-S5)
    # =========================================================================

    @staticmethod
    def get_country_embargo_rule(
        db: Session, tenant_id: uuid.UUID, country_code: str
    ) -> Optional[CountryEmbargoRule]:
        return (
            db.query(CountryEmbargoRule)
            .filter(
                CountryEmbargoRule.tenant_id == tenant_id,
                CountryEmbargoRule.country_code == country_code.upper(),
                CountryEmbargoRule.is_active == True,
            )
            .first()
        )

    @staticmethod
    def create_end_use_questionnaire(
        db: Session,
        tenant_id: uuid.UUID,
        party_name: str,
        shipment_id: Optional[uuid.UUID],
        form_version: str,
        end_user_category: str,
        military_end_use: bool,
        wmd_nuclear_application: bool,
        intended_use_description: str,
        status: str,
        valid_until: Optional[datetime],
        submitted_by: Optional[uuid.UUID],
    ) -> EndUseQuestionnaire:
        q = EndUseQuestionnaire(
            questionnaire_id=uuid.uuid4(),
            tenant_id=tenant_id,
            party_name=party_name,
            shipment_id=shipment_id,
            form_version=form_version,
            end_user_category=end_user_category,
            military_end_use=military_end_use,
            wmd_nuclear_application=wmd_nuclear_application,
            intended_use_description=intended_use_description,
            status=status,
            valid_until=valid_until,
            submitted_by=submitted_by,
        )
        db.add(q)
        db.commit()
        db.refresh(q)
        return q
