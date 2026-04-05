import json

from app.core.chroma_client import get_vector_store


def sanitize_metadata(metadata):
    sanitized = {}

    for key, value in (metadata or {}).items():
        if isinstance(value, dict):
            sanitized[key] = json.dumps(value)
        elif isinstance(value, list):
            if value:
                sanitized[key] = value
        elif value is not None:
            sanitized[key] = value

    return sanitized


class VectorDB:
    def __init__(self, vector_store_instance=None):
        self.vector_store = vector_store_instance or get_vector_store()

    def upsert_to_vector_db(self, new_chunks):
        for chunk in new_chunks:
            new_hash = chunk.metadata.get("content_hash")
            source = chunk.metadata.get("source")

            existing_docs = self.vector_store.get(
                where={"content_hash": new_hash}
            )

            if existing_docs["ids"]:
                continue

            chunk.metadata = sanitize_metadata(chunk.metadata)
            self.vector_store.add_documents([chunk])
            print(f"Indexed chunk from {source}")

    def similarity_search(self, query, k=6):
        docs = self.vector_store.similarity_search(query, k=k)

        print("\n=== VECTOR SEARCH DEBUG ===")
        print("QUERY:", query)
        print("RESULTS:", len(docs))

        for i, doc in enumerate(docs, 1):
            print(f"\n--- RESULT {i} ---")
            print("SOURCE:", doc.metadata.get("source"))
            print("ENDPOINT:", doc.metadata.get("endpoint"))
            print(doc.page_content[:500])

        return docs

    def search_by_endpoint(self, endpoint_name):
        results = self.vector_store.get(
            where={"endpoint": endpoint_name}
        )

        return results
