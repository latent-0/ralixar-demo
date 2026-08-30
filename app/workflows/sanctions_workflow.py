from datetime import timedelta
from typing import Any, Dict
from temporalio import activity, workflow
from app.db.session import SessionLocal
from app.sanctions.lists.fetcher import LiveWatchlistFeedFetcher
from app.sanctions.lists.manager import SanctionsListManager


@activity.defn
async def sync_sanctions_watchlist_activity(input_data: Dict[str, Any]) -> Dict[str, Any]:
    list_code = input_data.get("list_code", "OFAC_SDN")
    db = SessionLocal()
    try:
        # Fetch live feed or fallback
        feed_data = LiveWatchlistFeedFetcher.fetch_and_parse_list(list_code)

        # Ingest and detect delta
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

        return {
            "status": "COMPLETED",
            "list_code": list_code,
            "feed_source": feed_data["feed_source"],
            "version": feed_data["version"],
            "new_entries_inserted": ingest_res["new_entries_inserted"],
            "entries_updated": ingest_res["entries_updated"],
            "total_entries": ingest_res["total_entries"],
        }
    finally:
        db.close()


@workflow.defn
class SanctionsWatchlistSyncWorkflow:
    """
    Temporal Scheduled Workflow for automated daily synchronization of global watchlists.
    """
    @workflow.run
    async def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        workflow.logger.info(f"Starting SanctionsWatchlistSyncWorkflow for {input_data.get('list_code', 'ALL')}")

        sync_result = await workflow.execute_activity(
            sync_sanctions_watchlist_activity,
            input_data,
            start_to_close_timeout=timedelta(minutes=10),
        )

        return {
            "workflow": "SanctionsWatchlistSyncWorkflow",
            "sync_result": sync_result,
            "status": "COMPLETED",
        }
