import hashlib

def generate_text_hash(text: str) -> str:
    """Creates a unique deterministic hash for a string."""
    return hashlib.md5(text.encode('utf-8')).hexdigest()

def prepare_chunks_for_vault(chunks):
    processed_chunks = []
    
    for chunk in chunks:
        # Generate the hash of the current text
        content_hash = generate_text_hash(chunk.page_content)
        
        # Add the hash to existing metadata
        chunk.metadata["content_hash"] = content_hash
        processed_chunks.append(chunk)
        
    return processed_chunks