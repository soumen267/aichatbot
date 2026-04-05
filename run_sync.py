import asyncio
from app.jobs.docs_sync_job import DocsSyncJob

async def main():
    job = DocsSyncJob()
    await job.sync_docs()

if __name__ == "__main__":
    asyncio.run(main())