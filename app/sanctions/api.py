import uuid
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_current_user
from app.models.user import User
from app.sanctions.service import SanctionsService
from app.sanctions.repository import SanctionsRepository
from app.sanctions.lists.manager import SanctionsListManager
from app.sanctions.schemas import (
    PartyScreenRequest,
    ScreeningResultResponse,
    TransactionScreenRequest,
    TransactionScreenResponse,
    TenantScreeningConfigSchema,
    TenantScreeningConfigUpdate,
    CaseSummarySchema,
    DispositionCreateRequest,
    DispositionResponseSchema,
    BulkDispositionRequest,
    SuppressionRuleSchema,
    WatchlistIngestRequest,
    DeltaRescreenResponse,
    OwnershipLinkCreate,
    OwnershipGraphResponse,
    EmbargoEvaluateRequest,
    EndUseQuestionnaireCreate,
    EndUseQuestionnaireResponse,
)

router = APIRouter(prefix="/sanctions", tags=["Restricted Party & Sanctions Screening (Epic 4)"])


# =============================================================================
# 1. Benchmark Data Seeding & Lists (E4-S1, E4-S2)
# =============================================================================

@router.post("/seed-benchmark", summary="Seed baseline global watchlists (OFAC, BIS, EU, UN, UK, MHA)")
def seed_benchmark_lists(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return SanctionsListManager.seed_benchmark_lists(db)


@router.post("/lists/ingest", summary="Ingest / update a global watchlist dataset with checksum and delta detection")
def ingest_watchlist_dataset(
    req: WatchlistIngestRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return SanctionsListManager.ingest_list_update(
        db=db,
        list_code=req.list_code,
        list_name=req.list_name,
        issuing_authority=req.issuing_authority,
        jurisdiction=req.jurisdiction,
        version=req.version,
        entries=[e.model_dump() for e in req.entries],
        source_url=req.source_url,
    )


@router.post("/lists/sync-live", summary="Fetch live public government feed (OFAC/UN/EU) and auto-sync delta")
def sync_live_government_feed(
    list_code: str = Query(default="OFAC_SDN", description="OFAC_SDN, UN_SANCTIONS, EU_CONSOLIDATED"),
    auto_rescreen: bool = Query(default=True, description="Automatically trigger delta re-screening on existing parties"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.sanctions.lists.fetcher import LiveWatchlistFeedFetcher
    feed_data = LiveWatchlistFeedFetcher.fetch_and_parse_list(list_code)

    ingest_res = SanctionsListManager.ingest_list_update(
        db=db,
        list_code=feed_data["list_code"],
        list_name=f"{feed_data['list_code']} Consolidated Watchlist",
        issuing_authority="Official Government / Sanctions Authority",
        jurisdiction="GLOBAL",
        version=feed_data["version"],
        entries=feed_data["entries"],
        source_url=feed_data["source_url"],
    )

    delta_res = None
    if auto_rescreen:
        delta_res = SanctionsService.run_delta_rescreening(
            db=db, list_code=list_code, since_version=feed_data["version"], current_user=current_user
        )

    return {
        "status": "COMPLETED",
        "feed_source": feed_data["feed_source"],
        "source_url": feed_data["source_url"],
        "ingestion_result": ingest_res,
        "delta_rescreening_result": delta_res.model_dump() if delta_res else None,
    }



# =============================================================================
# 2. Party & Transaction Screening (E4-S1)
# =============================================================================

@router.post("/screen/party", response_model=ScreeningResultResponse, summary="Real-time multi-tier party screening")
def screen_party(
    req: PartyScreenRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return SanctionsService.screen_single_party(db=db, req=req, current_user=current_user)


@router.post("/screen/transaction", response_model=TransactionScreenResponse, summary="Screen all transaction parties & evaluate embargoes")
def screen_transaction(
    req: TransactionScreenRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return SanctionsService.screen_transaction(db=db, req=req, current_user=current_user)


@router.get("/records/{screening_id}", response_model=ScreeningResultResponse, summary="Get provable screening certificate by ID")
def get_screening_record(
    screening_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = SanctionsRepository.get_screening_record(db, screening_id, current_user.tenant_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Screening record not found")

    matches_data = rec.details.get("matches", []) if rec.details else []
    return ScreeningResultResponse(
        screening_id=rec.screening_id,
        party_name=rec.party_name,
        party_type=rec.party_type,
        country_code=rec.country_code,
        tax_id=rec.tax_id,
        shipment_id=rec.shipment_id,
        document_id=rec.document_id,
        screening_type=rec.screening_type,
        overall_status=rec.overall_status,
        hold_status=rec.hold_status,
        highest_match_score=rec.highest_match_score,
        match_count=rec.match_count,
        matched_entity_id=rec.matched_entity_id,
        list_versions_snapshot=rec.list_versions_snapshot or {},
        certificate_hash=rec.certificate_hash,
        created_at=rec.created_at,
        matches=matches_data,
        cases_opened=[c.case_number for c in rec.cases] if rec.cases else [],
    )


# =============================================================================
# 3. Tenant Matching Calibration Configuration (E4-S1)
# =============================================================================

@router.get("/config", response_model=TenantScreeningConfigSchema, summary="Get tenant calibrated screening thresholds")
def get_tenant_config(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return SanctionsRepository.get_or_create_tenant_config(db, current_user.tenant_id)


@router.put("/config", response_model=TenantScreeningConfigSchema, summary="Update tenant calibrated screening thresholds")
def update_tenant_config(
    req: TenantScreeningConfigUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cfg = SanctionsRepository.get_or_create_tenant_config(db, current_user.tenant_id)
    return SanctionsRepository.update_tenant_config(db, cfg, req.model_dump(exclude_unset=True))


# =============================================================================
# 4. Continuous Re-Screening & Delta Engine (E4-S2)
# =============================================================================

@router.post("/delta-rescreen", response_model=DeltaRescreenResponse, summary="Trigger batch delta re-screening across tenant parties")
def run_delta_rescreening(
    list_code: str = Query(default="OFAC_SDN"),
    since_version: str = Query(default="1.0.0"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return SanctionsService.run_delta_rescreening(
        db=db, list_code=list_code, since_version=since_version, current_user=current_user
    )


# =============================================================================
# 5. Adjudication & Case Management (E4-S3)
# =============================================================================

@router.get("/cases", response_model=List[CaseSummarySchema], summary="Get compliance adjudication cases queue")
def list_adjudication_cases(
    status: Optional[str] = Query(None, description="OPEN, UNDER_REVIEW, ADJUDICATED, ESCALATED"),
    priority: Optional[str] = Query(None, description="HIGH, MEDIUM, LOW"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return SanctionsService.get_cases_queue(
        db=db, current_user=current_user, status=status, priority=priority, skip=skip, limit=limit
    )


@router.get("/cases/{case_id}", summary="Get detailed case information and match evidence")
def get_case_detail(
    case_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    case = SanctionsService.get_case_detail(db, case_id, current_user)
    return {
        "case_id": case.case_id,
        "case_number": case.case_number,
        "screening_id": case.screening_id,
        "matched_entry_id": case.matched_entry_id,
        "matched_entity_name": case.matched_entity_name,
        "match_score": case.match_score,
        "match_reasons": case.match_reasons,
        "case_priority": case.case_priority,
        "case_status": case.case_status,
        "is_sla_breached": case.is_sla_breached,
        "sla_due_at": case.sla_due_at,
        "assigned_to": case.assigned_to,
        "dispositions": [
            {
                "disposition_id": d.disposition_id,
                "disposition_type": d.disposition_type,
                "disposition_reason": d.disposition_reason,
                "hold_action_taken": d.hold_action_taken,
                "adjudicated_by": d.adjudicated_by,
                "adjudicated_at": d.adjudicated_at,
            }
            for d in case.dispositions
        ],
        "created_at": case.created_at,
    }


@router.post("/cases/{case_id}/disposition", response_model=DispositionResponseSchema, summary="Submit formal case adjudication disposition")
def disposition_case(
    case_id: uuid.UUID,
    req: DispositionCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return SanctionsService.disposition_case(db=db, case_id=case_id, req=req, current_user=current_user)


@router.post("/cases/bulk-disposition", summary="Bulk disposition multiple identical false-positive match pairs")
def bulk_disposition_cases(
    req: BulkDispositionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return SanctionsService.bulk_disposition(db=db, req=req, current_user=current_user)


@router.get("/suppression-rules", response_model=List[SuppressionRuleSchema], summary="List active suppression rules")
def list_suppression_rules(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return SanctionsRepository.list_suppression_rules(db, current_user.tenant_id, skip=skip, limit=limit)


# =============================================================================
# 6. Beneficial Ownership & 50%-Rule (E4-S4)
# =============================================================================

@router.post("/ownership/links", summary="Register corporate shareholding graph edge")
def add_ownership_link(
    req: OwnershipLinkCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return SanctionsService.add_ownership_link(db=db, req=req, current_user=current_user)


@router.get("/ownership/evaluate/{target_entity}", response_model=OwnershipGraphResponse, summary="Evaluate OFAC 50% cumulative ownership tree")
def evaluate_ownership_graph(
    target_entity: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return SanctionsService.evaluate_beneficial_ownership(db=db, target_entity=target_entity, current_user=current_user)


# =============================================================================
# 7. Embargoes & End-Use Questionnaires (E4-S5)
# =============================================================================

@router.post("/embargo/evaluate", summary="Evaluate country risk, comprehensive & sectoral embargoes, and HS chapters")
def evaluate_embargo(
    req: EmbargoEvaluateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return SanctionsService.evaluate_embargo(db=db, req=req, current_user=current_user)


@router.post("/end-use/questionnaires", response_model=EndUseQuestionnaireResponse, summary="Submit digital End-Use / SCOMET questionnaire")
def submit_end_use_questionnaire(
    req: EndUseQuestionnaireCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return SanctionsService.submit_end_use_questionnaire(db=db, req=req, current_user=current_user)
