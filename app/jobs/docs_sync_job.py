import json
import os

from app.core.chroma_client import get_vector_store
from app.core.vector_db import VectorDB
from app.services.doc_loader import load_sticky_docs
from app.services.embedding_service import prepare_chunks_for_vault
from app.services.rag_service import split_documents


class DocsSyncJob:
    def __init__(self):
        self.vector_db = VectorDB(get_vector_store())
        self.schema_path = "app/data/endpoints.json"

    def load_existing_schemas(self):
        if not os.path.exists(self.schema_path):
            return {}
        with open(self.schema_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_endpoint_schemas(self, raw_docs):
        os.makedirs(os.path.dirname(self.schema_path), exist_ok=True)

        existing_schemas = self.load_existing_schemas()
        schemas = {}
        for doc in raw_docs:
            endpoint = doc.metadata.get("endpoint")
            if not endpoint or endpoint == "unknown":
                continue

            sample_payload = doc.metadata.get("sample_payload", "{}")
            if isinstance(sample_payload, str):
                try:
                    sample_payload = json.loads(sample_payload)
                except json.JSONDecodeError:
                    sample_payload = {}

            existing_entry = existing_schemas.get(f"/api/{endpoint}", {})
            schemas[f"/api/{endpoint}"] = {
                **existing_entry,
                "method": doc.metadata.get("method", "unknown"),
                "request_fields": doc.metadata.get("request_fields", []),
                "sample_payload": sample_payload,
                "source": doc.metadata.get("source"),
            }

        for endpoint, existing_entry in existing_schemas.items():
            if endpoint not in schemas:
                schemas[endpoint] = existing_entry

        with open(self.schema_path, "w", encoding="utf-8") as f:
            json.dump(schemas, f, indent=2)

    async def sync_docs(self):
        print("--- Crawling Sticky.io Docs ---")

        raw_docs = await load_sticky_docs()
        self.save_endpoint_schemas(raw_docs)
        chunks = split_documents(raw_docs)

        # ✅ MUST generate content hashes
        hashed_chunks = prepare_chunks_for_vault(chunks)

        print("TOTAL RAW DOCS:", len(raw_docs))
        print("TOTAL CHUNKS:", len(chunks))
        print("TOTAL HASHED CHUNKS:", len(hashed_chunks))

        print("--- Syncing with Vector Database ---")
        self.vector_db.upsert_to_vector_db(hashed_chunks)

        print("--- Sync Job Complete! ---")
