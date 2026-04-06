import html
import json
import re
from urllib.parse import parse_qsl, urlparse

import requests
from langchain_core.documents import Document

BASE = "https://developer-prod.sticky.io"
COLLECTION_URL = (
    "https://developer-prod.sticky.io/api/collections/"
    "3906964/RWThUgGX?segregateAuth=true&versionTag=latest"
)


def strip_html(value: str) -> str:
    if not value:
        return ""
    text = re.sub(r"<[^>]+>", " ", value)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def normalize_endpoint(name: str, request_url) -> str:
    if isinstance(request_url, str) and request_url:
        endpoint = request_url.rstrip("/").split("{{api_ext}}")[-1].strip("/")
        if endpoint:
            return endpoint

    endpoint = (name or "").strip().lower().replace(" ", "_").replace("-", "_")
    endpoint = re.sub(r"[^a-z0-9_]", "", endpoint)
    return endpoint or "unknown"


def extract_sample_payload(raw_body: str):
    if not raw_body:
        return {}

    cleaned = raw_body.replace("\r", "").strip()
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass

    return {}


def payload_score(value):
    if isinstance(value, dict):
        return len(value) + sum(payload_score(item) for item in value.values())
    if isinstance(value, list):
        return len(value) + sum(payload_score(item) for item in value)
    return 1 if value not in (None, "") else 0


def extract_payload_from_url(url_data):
    if isinstance(url_data, str) and url_data:
        parsed = urlparse(url_data)
        payload = dict(parse_qsl(parsed.query, keep_blank_values=True))
        return payload if payload else {}

    if isinstance(url_data, dict):
        query = url_data.get("query", [])
        payload = {}
        for param in query:
            key = param.get("key")
            if not key or key in payload:
                continue
            payload[key] = param.get("value", "")
        if payload:
            return payload

        raw_url = url_data.get("raw")
        if raw_url:
            parsed = urlparse(raw_url)
            raw_payload = dict(parse_qsl(parsed.query, keep_blank_values=True))
            if raw_payload:
                return raw_payload

    return {}


def extract_sample_payload_from_item(item: dict):
    request = item.get("request", {})

    raw_body = request.get("body", {}).get("raw", "")
    payload = extract_sample_payload(raw_body)
    if payload:
        return payload

    payload = extract_payload_from_url(request.get("url"))
    if payload:
        return payload

    candidates = []

    for response in item.get("response", []):
        original_request = response.get("originalRequest", {})
        payload = extract_sample_payload(original_request.get("body", {}).get("raw", ""))
        if payload:
            candidates.append(payload)

        payload = extract_payload_from_url(original_request.get("url"))
        if payload:
            candidates.append(payload)

    if not candidates:
        return {}

    return max(candidates, key=payload_score)


def extract_request_fields(description: str, sample_payload: dict):
    fields = list(sample_payload.keys())

    if fields:
        return fields

    matches = re.findall(
        r"<td><code>([A-Za-z0-9_]+)</code></td>",
        description or "",
        flags=re.IGNORECASE,
    )

    unique = []
    for field in matches:
        if field not in unique:
            unique.append(field)

    return unique


def iter_collection_items(items):
    for item in items:
        child_items = item.get("item")
        if child_items:
            yield from iter_collection_items(child_items)
            continue
        yield item


def build_document(item):
    request = item.get("request", {})
    name = item.get("name", "")
    method = request.get("method", "unknown")
    request_url = request.get("url")
    description = request.get("description", "")
    raw_body = request.get("body", {}).get("raw", "")

    endpoint = normalize_endpoint(name, request_url)
    sample_payload = extract_sample_payload_from_item(item)
    request_fields = extract_request_fields(description, sample_payload)
    source = f"{BASE}/#{endpoint}"

    doc_parts = [
        f"Endpoint: /api/{endpoint}",
        f"Method: {method}",
    ]

    if raw_body:
        doc_parts.append("Sample Request Body:")
        doc_parts.append(raw_body)

    if request_fields:
        doc_parts.append("Request Fields:")
        doc_parts.append("\n".join(request_fields))

    plain_description = strip_html(description)
    if plain_description:
        doc_parts.append("Description:")
        doc_parts.append(plain_description)

    page_content = "\n\n".join(part for part in doc_parts if part)

    return Document(
        page_content=page_content,
        metadata={
            "source": source,
            "endpoint": endpoint,
            "method": method,
            "request_fields": request_fields,
            "sample_payload": json.dumps(sample_payload),
            "has_php": "curl_setopt" in raw_body.lower() or "<?php" in raw_body.lower(),
        },
    )


async def crawl_docs():
    response = requests.get(COLLECTION_URL, timeout=30)
    response.raise_for_status()
    collection = response.json()

    docs = []
    seen = set()

    for item in iter_collection_items(collection.get("item", [])):
        request = item.get("request", {})
        request_url = request.get("url")
        name = item.get("name", "")
        endpoint = normalize_endpoint(name, request_url)

        if endpoint in seen or endpoint == "unknown":
            continue

        seen.add(endpoint)
        doc = build_document(item)
        docs.append(doc)
        print("CRAWLED:", endpoint, doc.metadata["source"])

    print("TOTAL LIVE DOCS:", len(docs))
    return docs


async def load_sticky_docs():
    return await crawl_docs()
