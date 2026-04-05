from langchain_core.documents import Document
from app.services.doc_loader import load_sticky_docs
from app.services.embedding_service import prepare_chunks_for_vault
from app.core.vector_db import VECTOR_STORE

VECTOR_STORE.clear()

rows = load_sticky_docs()

docs = []
for row in rows:
    docs.append(
        Document(
            page_content=row["content"],
            metadata={"url": row["url"]}
        )
    )

chunks = prepare_chunks_for_vault(docs)

VECTOR_STORE.extend(chunks)

print("✅ sticky docs indexed:", len(VECTOR_STORE))