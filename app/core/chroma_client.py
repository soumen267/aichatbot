from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

_embedding = None
_vector_store = None


def get_embedding():
    global _embedding
    if _embedding is None:
        _embedding = OllamaEmbeddings(model="nomic-embed-text")
    return _embedding


def get_vector_store():
    global _vector_store
    if _vector_store is None:
        _vector_store = Chroma(
            collection_name="sticky_docs",
            embedding_function=get_embedding(),
            persist_directory="storage/chroma"
        )
    return _vector_store
