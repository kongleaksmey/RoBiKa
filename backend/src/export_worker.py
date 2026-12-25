import asyncio
import os
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from src.database import AsyncSessionLocal
from src.models.export_job import ExportJob
from src.services.exporter import GoogleSheetsExporter


async def process_one_job():
    async with AsyncSessionLocal() as db:
        now = datetime.now(timezone.utc)
        result = await db.execute(
            select(ExportJob)
            .where(
                ExportJob.status.in_(("PENDING", "RETRY")),
                ExportJob.available_at <= now,
            )
            .order_by(ExportJob.created_at)
            .limit(1)
        )
        job = result.scalar_one_or_none()
        if not job:
            return False

        job.status = "PROCESSING"
        job.attempt_count = (job.attempt_count or 0) + 1
        await db.commit()

        success = await GoogleSheetsExporter(db).sync_report_to_sheet(str(job.report_id))
        if success:
            job.status = "SUCCESS"
            job.error_details = None
        elif job.attempt_count >= job.max_attempts:
            job.status = "FAILED"
        else:
            job.status = "RETRY"
            job.available_at = datetime.now(timezone.utc) + timedelta(minutes=5 * job.attempt_count)
        await db.commit()
        return True


async def main():
    poll_seconds = float(os.getenv("EXPORT_WORKER_POLL_SECONDS", "5"))
    while True:
        await process_one_job()
        await asyncio.sleep(poll_seconds)


if __name__ == "__main__":
    asyncio.run(main())
