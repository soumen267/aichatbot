import json
import html
import re
from urllib.parse import parse_qsl, urlparse

import requests
from bs4 import BeautifulSoup

KONNEKTIVE_DOCS_ROOT = "https://apidocs.konnektive.com/"
KONNEKTIVE_DOCS_INDEX = "https://api.konnektive.com/docs/leads_import/"


def slugify_label(value: str):
    value = (value or "").strip().lower().replace(" ", "_").replace("-", "_")
    return re.sub(r"[^a-z0-9_]", "", value)


def build_endpoint_from_label(label: str):
    slug = slugify_label(label)
    special_cases = {
        "import_lead": "/api/leads_import",
        "preauth_order": "/api/order_preauth",
        "import_order": "/api/order_import",
        "order_sales_tax": "/api/order_sales_tax",
        "order_surcharge": "/api/order_surcharge",
        "import_upsale": "/api/upsale_import",
        "confirm_order": "/api/order_confirm",
        "query_orders": "/api/order_query",
        "refund_order": "/api/order_refund",
        "cancel_order": "/api/order_cancel",
        "order_qa": "/api/order_qa",
        "update_fulfillment": "/api/fulfillment_update",
        "rerun_declined_sale": "/api/rerun_sale",
        "query_purchases": "/api/purchase_query",
        "update_purchase": "/api/purchase_update",
        "cancel_purchase": "/api/purchase_cancel",
        "refund_purchase": "/api/purchase_refund",
        "pause_purchase": "/api/purchase_pause",
        "import_click": "/api/click_import",
        "confirm_paypal": "/api/confirm_paypal",
        "query_customers": "/api/customer_query",
        "add_customer_note": "/api/customer_note_add",
        "update_customer": "/api/customer_update",
        "update_customer_card": "/api/customer_card_update",
        "blacklist_customer": "/api/customer_blacklist",
        "query_customer_history": "/api/customer_history_query",
        "query_customer_contracts": "/api/customer_contract_query",
        "query_club_memberships": "/api/club_query",
        "cancel_club_membership": "/api/club_cancel",
        "reactivate_club_membership": "/api/club_reactivate",
        "update_club_membership": "/api/club_update",
        "query_transactions": "/api/transaction_query",
        "update_transactions": "/api/transaction_update",
        "refund_transactions": "/api/transaction_refund",
        "composite_data_query": "/api/composite_query",
        "transaction_range_select": "/api/transaction_list",
        "mid_summary_report": "/api/report_mid_summary",
        "retention_report": "/api/report_retention",
        "query_campaign": "/api/campaign_query",
    }
    return special_cases.get(slug, f"/api/{slug}")


def build_request_url(endpoint: str):
    suffix = endpoint.replace("/api/", "")
    special_cases = {
        "leads_import": "leads/import/",
        "order_preauth": "order/preauth/",
        "order_import": "order/import/",
        "order_sales_tax": "order/salestax/",
        "order_surcharge": "order/surcharge/",
        "upsale_import": "upsale/import/",
        "order_confirm": "order/confirm/",
        "order_query": "order/query/",
        "order_refund": "order/refund/",
        "order_cancel": "order/cancel/",
        "order_qa": "order/qa/",
        "fulfillment_update": "fulfillment/update/",
        "rerun_sale": "sale/rerun/",
        "purchase_query": "purchase/query/",
        "purchase_update": "purchase/update/",
        "purchase_cancel": "purchase/cancel/",
        "purchase_refund": "purchase/refund/",
        "purchase_pause": "purchase/pause/",
        "click_import": "landers/clicks/import/",
        "confirm_paypal": "transactions/confirmPaypal",
        "customer_query": "customer/query/",
        "customer_note_add": "customer/note/add/",
        "customer_update": "customer/update/",
        "customer_card_update": "customer/card/update/",
        "customer_blacklist": "customer/blacklist/",
        "customer_history_query": "customer/history/query/",
        "customer_contract_query": "customer/contract/query/",
        "club_query": "club/query/",
        "club_cancel": "club/cancel/",
        "club_reactivate": "club/reactivate/",
        "club_update": "club/update/",
        "transaction_query": "transaction/query/",
        "transaction_update": "transaction/update/",
        "transaction_refund": "transaction/refund/",
        "composite_query": "composite/query/",
        "transaction_list": "transaction/list/",
        "report_mid_summary": "report/midsummary/",
        "report_retention": "report/retention/",
        "campaign_query": "campaign/query/",
    }
    return f"https://api.konnektive.com/{special_cases.get(suffix, suffix + '/')}"


def fetch_konnective_root_html():
    response = requests.get(KONNEKTIVE_DOCS_ROOT, timeout=30)
    response.raise_for_status()
    return response.text


def fetch_page_html(url: str):
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return response.text


def make_doc_page_url(label: str):
    return f"{KONNEKTIVE_DOCS_INDEX}{slugify_label(label)}/"


def resolve_collection_url():
    html_text = fetch_konnective_root_html()
    match = re.search(r'https://apidocs\.konnektive\.com/api/collections/[^"< ]+', html_text)
    if not match:
        return None
    return html.unescape(match.group(0)).replace("&amp;", "&").replace("&#x3D;", "=")


def fetch_collection_json():
    collection_url = resolve_collection_url()
    if not collection_url:
        return None
    response = requests.get(collection_url, timeout=30)
    response.raise_for_status()
    return response.json()


def iter_collection_items(items):
    for item in items:
        child_items = item.get("item")
        if child_items:
            yield from iter_collection_items(child_items)
            continue
        yield item


def extract_sample_payload_from_collection_item(item: dict):
    responses = item.get("response", [])
    for response in responses:
        original_request = response.get("originalRequest", {})
        url_data = original_request.get("url", {})

        if isinstance(url_data, dict):
            query_params = url_data.get("query", [])
            payload = {}
            for param in query_params:
                key = param.get("key")
                value = param.get("value", "")
                if key and key not in payload:
                    payload[key] = value
            if payload:
                return payload

            raw_url = url_data.get("raw")
            if raw_url:
                parsed = urlparse(raw_url)
                raw_payload = dict(parse_qsl(parsed.query, keep_blank_values=True))
                if raw_payload:
                    return raw_payload

    return {}


def build_entry_from_collection_item(item: dict):
    label = item.get("name", "").strip()
    if not label:
        return None, None

    endpoint = build_endpoint_from_label(label)
    request = item.get("request", {})
    request_url = request.get("url")
    description = request.get("description", "")
    method = str(request.get("method") or "POST").upper()

    if isinstance(request_url, str) and request_url:
        resolved_request_url = request_url
    elif isinstance(request_url, dict):
        resolved_request_url = request_url.get("raw") or build_request_url(endpoint)
    else:
        resolved_request_url = build_request_url(endpoint)

    soup = BeautifulSoup(description or "", "html.parser")
    request_fields = parse_request_fields_from_soup(soup)
    sample_payload = extract_sample_payload_from_collection_item(item)

    if not request_fields and sample_payload:
        request_fields = list(sample_payload.keys())

    source = make_doc_page_url(label)

    return endpoint, {
        "provider": "konnective",
        "type": "api",
        "display_name": label,
        "aliases": [label.lower()],
        "method": method,
        "request_fields": request_fields,
        "sample_payload": sample_payload,
        "verified_payload": bool(sample_payload),
        "request_url": resolved_request_url.split("?")[0],
        "source": source,
    }


def extract_konnective_pages(html: str):
    soup = BeautifulSoup(html, "html.parser")
    unique = []
    seen = set()

    for link in soup.find_all("a"):
        text = " ".join(link.get_text(" ", strip=True).split())
        if not text or text.lower() == "introduction":
            continue

        parent_text = " ".join(link.parent.get_text(" ", strip=True).split())
        if not parent_text.upper().startswith("POST "):
            continue

        label = text
        if label in seen:
            continue

        seen.add(label)
        unique.append({
            "label": label,
            "doc_url": make_doc_page_url(label),
        })

    return unique


def parse_request_url_from_soup(soup: BeautifulSoup):
    text = soup.get_text("\n", strip=True)
    match = re.search(r"https://api\.konnektive\.com/[^\s\"'<>]+", text, flags=re.IGNORECASE)
    if match:
        return match.group(0).rstrip(")")
    return None


def parse_method_from_soup(soup: BeautifulSoup):
    text = soup.get_text(" ", strip=True)
    match = re.search(r"\b(POST|GET)\b", text)
    return match.group(1).upper() if match else "unknown"


def parse_request_fields_from_soup(soup: BeautifulSoup):
    fields = []
    for row in soup.find_all("tr"):
        cells = row.find_all(["td", "th"])
        if len(cells) < 1:
            continue
        candidate = cells[0].get_text(" ", strip=True)
        candidate = re.sub(r"\s+", "", candidate)
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", candidate):
            lowered = candidate.lower()
            if lowered not in {"field", "type", "description", "required"} and candidate not in fields:
                fields.append(candidate)
    return fields


def parse_sample_payload_from_soup(soup: BeautifulSoup):
    text = soup.get_text("\n", strip=True)
    match = re.search(r"https://api\.konnektive\.com/[^\s\"'<>]+", text, flags=re.IGNORECASE)
    if not match:
        return {}

    parsed = urlparse(match.group(0))
    query_pairs = parse_qsl(parsed.query, keep_blank_values=True)
    payload = {}
    for key, value in query_pairs:
        if key not in payload:
            payload[key] = value
    return payload


def parse_endpoint_page(doc_url: str):
    html = fetch_page_html(doc_url)
    soup = BeautifulSoup(html, "html.parser")
    request_url = parse_request_url_from_soup(soup)
    method = parse_method_from_soup(soup)
    request_fields = parse_request_fields_from_soup(soup)
    sample_payload = parse_sample_payload_from_soup(soup)
    verified_payload = bool(sample_payload)

    if not request_fields and sample_payload:
        request_fields = list(sample_payload.keys())

    return {
        "method": method,
        "request_url": request_url,
        "request_fields": request_fields,
        "sample_payload": sample_payload,
        "verified_payload": verified_payload,
    }


def build_konnective_endpoint_map():
    output = {}
    collection = fetch_collection_json()

    if collection:
        for item in iter_collection_items(collection.get("item", [])):
            endpoint, entry = build_entry_from_collection_item(item)
            if endpoint and entry:
                output[endpoint] = entry
    else:
        html_text = fetch_konnective_root_html()
        pages = extract_konnective_pages(html_text)
        for item in pages:
            label = item["label"]
            doc_url = item["doc_url"]
            endpoint = build_endpoint_from_label(label)
            parsed = parse_endpoint_page(doc_url)
            output[endpoint] = {
                "provider": "konnective",
                "type": "api",
                "display_name": label,
                "aliases": [label.lower()],
                "method": parsed["method"] if parsed["method"] != "unknown" else "POST",
                "request_fields": parsed["request_fields"],
                "sample_payload": parsed["sample_payload"],
                "verified_payload": parsed["verified_payload"],
                "request_url": parsed["request_url"] or build_request_url(endpoint),
                "source": doc_url,
            }

    output["/api/konnective_api_documentation"] = {
        "provider": "konnective",
        "type": "documentation",
        "display_name": "Konnektive API Documentation",
        "aliases": [
            "konnective docs",
            "konnective documentation",
            "konnective api documentation",
        ],
        "method": "unknown",
        "request_fields": [],
        "sample_payload": {},
        "source": "https://apidocs.konnektive.com/",
    }

    return output


def save_konnective_endpoint_map(path: str = "app/data/konnective_endpoints.generated.json"):
    data = build_konnective_endpoint_map()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return path, len(data)
