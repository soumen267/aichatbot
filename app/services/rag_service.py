import logging
import re

from langchain_core.documents import Document
from langchain_ollama import OllamaLLM
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.chroma_client import get_vector_store
from app.core.vector_db import VectorDB
from app.services.endpoint_schema_service import EndpointSchemaService
from app.utils.prompt_builder import build_rag_prompt

schema_service = EndpointSchemaService()
logger = logging.getLogger(__name__)
_vector_db = None
_llm = None

IGNORED_FIELD_NAMES = {
    "post",
    "get",
    "put",
    "delete",
    "api",
    "curl",
    "php",
    "json",
    "response",
    "request",
    "required",
    "optional",
    "field",
    "fields",
    "parameter",
    "parameters",
    "description",
    "type",
    "string",
    "integer",
    "boolean",
    "array",
    "object",
    "example",
    "body",
    "header",
    "headers",
    "authorization",
    "username",
    "password",
}


def extract_endpoint_from_query(query: str):
    endpoint = schema_service.extract_endpoint_from_query(query)
    if not endpoint:
        return None
    return endpoint.split("/")[-1]


def get_vector_db():
    global _vector_db
    if _vector_db is None:
        _vector_db = VectorDB(get_vector_store())
    return _vector_db


def get_llm():
    global _llm
    if _llm is None:
        _llm = OllamaLLM(model="llama3")
    return _llm


def enrich_document_metadata(doc: Document):
    text = doc.page_content

    endpoint_match = re.search(r"(/api/[a-zA-Z0-9_/-]+)", text)
    method_match = re.search(r"\b(GET|POST|PUT|DELETE)\b", text)

    doc.metadata["endpoint"] = doc.metadata.get(
        "endpoint",
        endpoint_match.group(1).split("/")[-1] if endpoint_match else "unknown",
    )
    doc.metadata["method"] = (
        method_match.group(1) if method_match else "unknown"
    )

    return doc


def is_complete_php_curl_example(text: str) -> bool:
    text_lower = text.lower()
    required_markers = [
        "$ch = curl_init()",
        "curl_exec($ch)",
        "curl_close($ch)",
    ]
    return all(marker in text_lower for marker in required_markers)


def is_code_like_chunk(text: str) -> bool:
    text_lower = text.lower()
    return any(
        marker in text_lower
        for marker in [
            "curl_setopt_array",
            "curl_setopt",
            "curl_exec($ch)",
            "<?php",
        ]
    )


def split_documents(documents):
    split_docs = []

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=100,
        separators=[
            "```php",
            "/api/",
            "POST",
            "GET",
            "\n\n",
            "\n",
            " ",
        ],
    )

    for doc in documents:
        content = doc.page_content

        php_blocks = re.findall(
            r"```php(.*?)```",
            content,
            re.DOTALL | re.IGNORECASE,
        )

        for block in php_blocks:
            split_docs.append(
                Document(
                    page_content=f"```php{block}```",
                    metadata=doc.metadata.copy(),
                )
            )

        normal_chunks = splitter.split_documents([doc])

        for chunk in normal_chunks:
            split_docs.append(chunk)

    return split_docs


def normalize_field_name(field: str):
    field = field.strip().lower().replace("-", "_").replace(" ", "_")
    field = re.sub(r"[^a-z0-9_]", "", field)

    if not field:
        return None

    if len(field) < 2 or field in IGNORED_FIELD_NAMES:
        return None

    if field.isdigit():
        return None

    return field


def extract_request_fields_from_context(context: str):
    found_fields = []

    def add_field(candidate: str):
        normalized = normalize_field_name(candidate)
        if normalized and normalized not in found_fields:
            found_fields.append(normalized)

    for field in re.findall(r'"([a-zA-Z0-9_]+)"\s*:', context):
        add_field(field)

    for field in re.findall(r"'([a-zA-Z0-9_]+)'\s*=>", context):
        add_field(field)

    for field in re.findall(
        r"(?im)^(?:\|\s*)?([a-z][a-z0-9_]{1,40})(?:\s*\|\s*[^|\n]+){1,5}\s*$",
        context,
    ):
        add_field(field)

    section_match = re.search(
        r"(?is)(request body|request fields|request parameters|parameters|required fields)(.*?)(response|example|curl|php|$)",
        context,
    )
    if section_match:
        section_text = section_match.group(2)
        for line in section_text.splitlines():
            line = line.strip(" -\t|:")
            table_match = re.match(r"([a-z][a-z0-9_]{1,40})\b", line, re.IGNORECASE)
            if table_match:
                add_field(table_match.group(1))

    return found_fields


def generate_php_curl_from_context(context, endpoint):
    unique_fields = extract_request_fields_from_context(context)

    endpoint_path = endpoint if str(endpoint).startswith("/api/") else f"/api/{endpoint}"
    payload_template = schema_service.get_payload_template(endpoint_path)

    if not unique_fields and payload_template:
        unique_fields = list(payload_template.keys())

    if not unique_fields:
        return None

    payload_lines = []
    for field in unique_fields[:10]:
        value = payload_template.get(field, "")
        payload_lines.append(f'    "{field}" => "{value}",')

    payload = "\n".join(payload_lines)

    return (
        "<?php\n\n"
        f'$url = "https://YOUR_APPKEY.sticky.io/api/{endpoint}";\n\n'
        "$payload = [\n"
        f"{payload}\n"
        "];\n\n"
        "$ch = curl_init();\n"
        "curl_setopt_array($ch, [\n"
        "    CURLOPT_URL => $url,\n"
        "    CURLOPT_RETURNTRANSFER => true,\n"
        "    CURLOPT_POST => true,\n"
        "    CURLOPT_POSTFIELDS => json_encode($payload),\n"
        "    CURLOPT_HTTPHEADER => [\n"
        '        "Content-Type: application/json",\n'
        '        "Authorization: Basic " . base64_encode("USERNAME:PASSWORD")\n'
        "    ],\n"
        "]);\n\n"
        "$response = curl_exec($ch);\n"
        "curl_close($ch);\n"
        "echo $response;\n"
        "?>"
    )


def build_complete_code_from_doc(doc: Document, endpoint: str | None):
    content = doc.page_content
    doc_endpoint = doc.metadata.get("endpoint")
    resolved_endpoint = endpoint or doc_endpoint

    if not resolved_endpoint or resolved_endpoint == "unknown":
        match = re.search(r"/api/([a-zA-Z0-9_/-]+)", content, re.IGNORECASE)
        if match:
            resolved_endpoint = match.group(1).split("/")[-1]

    if not resolved_endpoint or resolved_endpoint == "unknown":
        return None

    return generate_php_curl_from_context(content, resolved_endpoint)


def get_rag_answer(user_query: str):
    endpoint = extract_endpoint_from_query(user_query)

    query_lower = user_query.lower()
    is_code_request = any(
        keyword in query_lower
        for keyword in ["php", "curl", "code", "request example"]
    )

    search_k = 8 if is_code_request else 4
    docs = get_vector_db().similarity_search(user_query, k=search_k)

    logger.info("Retrieved %s docs for query", len(docs))

    if is_code_request:
        endpoint_matched_docs = []
        if endpoint:
            endpoint_matched_docs = [
                doc for doc in docs
                if doc.metadata.get("endpoint") == endpoint
            ]

        prioritized_docs = endpoint_matched_docs + [
            doc for doc in docs if doc not in endpoint_matched_docs
        ]

        for doc in prioritized_docs:
            if is_complete_php_curl_example(doc.page_content):
                return schema_service.format_php_code_block(doc.page_content)

        for doc in prioritized_docs:
            if is_code_like_chunk(doc.page_content):
                generated_code = build_complete_code_from_doc(doc, endpoint)
                if generated_code:
                    return schema_service.format_php_code_block(generated_code)

        context = "\n".join([doc.page_content for doc in prioritized_docs])
        if endpoint:
            generated_code = generate_php_curl_from_context(context, endpoint)
            if generated_code:
                return schema_service.format_php_code_block(generated_code)
            return "No exact code example is present in the provided docs."

    context = "\n\n".join([doc.page_content for doc in docs])
    prompt = build_rag_prompt(context, user_query)

    return get_llm().invoke(prompt)
