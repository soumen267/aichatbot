from app.jobs.docs_sync_job import DocsSyncJob
from app.core.vector_db import VectorDB
from app.core.chroma_client import vector_store
from app.services.doc_loader import load_sticky_docs

# Initialize these globally or within your service class
sync_job = DocsSyncJob()
vector_db = VectorDB(vector_store)

def load_data():
    docs = load_sticky_docs()
    """
    Refined load_data that coordinates the sticky.io sync.
    """
    print("--- Starting Data Sync Service ---")
    try:
        # 1. This triggers the crawler and the hashing logic we built
        # It only updates the DB if changes are detected on sticky.io
        sync_job.sync_docs()
        
        # 2. Re-initialize or 'refresh' your local FAISS/Chroma search object
        # so the FastAPI app sees the latest updates.
        vector_db.refresh_index() 
        
        print("--- Data Sync Service Complete ---")
    except Exception as e:
        print(f"❌ Error during load_data: {e}")