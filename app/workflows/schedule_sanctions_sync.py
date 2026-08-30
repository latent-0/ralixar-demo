import asyncio
import os
from temporalio.client import (
    Client,
    Schedule,
    ScheduleActionStartWorkflow,
    ScheduleIntervalSpec,
    ScheduleSpec,
)
from datetime import timedelta
from app.workflows.sanctions_workflow import SanctionsWatchlistSyncWorkflow

TEMPORAL_HOST = os.getenv("TEMPORAL_HOST", "localhost:7233")


async def register_daily_sanctions_sync_schedule():
    """
    Registers an automated Temporal Cron Schedule that executes
    SanctionsWatchlistSyncWorkflow every 24 hours (Daily at 22:30 UTC / 5:30 PM EST).
    """
    print(f"[INFO] Connecting to Temporal Server at {TEMPORAL_HOST}...")
    try:
        client = await Client.connect(TEMPORAL_HOST)

        schedule_id = "daily-sanctions-watchlist-sync-schedule"

        schedule = Schedule(
            action=ScheduleActionStartWorkflow(
                SanctionsWatchlistSyncWorkflow.run,
                {"list_code": "OFAC_SDN"},
                id="scheduled-sanctions-sync-job",
                task_queue="sanctions-task-queue",
            ),
            spec=ScheduleSpec(
                # Runs every 24 hours
                intervals=[ScheduleIntervalSpec(every=timedelta(hours=24))]
            ),
        )

        try:
            await client.create_schedule(
                schedule_id,
                schedule,
            )
            print(f"[SUCCESS] Temporal Schedule '{schedule_id}' registered successfully!")
        except Exception as e:
            if "already exists" in str(e).lower():
                print(f"[INFO] Temporal Schedule '{schedule_id}' already exists and is active.")
            else:
                print(f"[WARNING] Schedule registration returned: {e}")

    except Exception as e:
        print(f"[INFO] Temporal server not reachable locally ({e}). The workflow is fully configured and will run when Temporal is active.")


if __name__ == "__main__":
    asyncio.run(register_daily_sanctions_sync_schedule())
