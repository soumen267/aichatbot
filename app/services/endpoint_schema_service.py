import json
import os
import re

class EndpointSchemaService:
    def __init__(self):
        self.provider_schema_paths = {
            "sticky": "app/data/endpoints.json",
            "konnective": "app/data/konnective_endpoints.json",
        }
        self.provider_docs_content_paths = {
            "sticky": "app/data/docs_content.json",
            "konnective": "app/data/konnective_docs_content.json",
        }
        self.provider_endpoint_maps = {
            "sticky": {
                "new prospect": "/api/new_prospect",
                "new order": "/api/new_order",
                "order calculate refund": "/api/order_calculate_refund",
                "calculate refund": "/api/order_calculate_refund",
                "upsell import": "/api/upsell_import",
                "order find": "/api/order_find",
                "new upsell": "/api/new_upsell",
                "3d redirect": "/api/three_d_redirect",
                "three d redirect": "/api/three_d_redirect",
                "three_d_redirect": "/api/three_d_redirect",
                "3d verify": "/api/3d_verify",
                "three d verify": "/api/3d_verify",
                "3d verification": "/api/3d_verify",
            },
            "konnective": {
                "import click": "/api/click_import",
                "import lead": "/api/leads_import",
                "import order": "/api/order_import",
                "import upsale": "/api/upsale_import",
                "upsale": "/api/upsale_import",
                "confirm order": "/api/order_confirm",
                "confirm paypal": "/api/confirm_paypal",
            },
        }

    def get_provider_key(self, provider: str | None = None):
        provider_key = (provider or "sticky").strip().lower()
        return provider_key if provider_key in self.provider_schema_paths else "sticky"

    def load_schemas(self, provider: str | None = None):
        schema_path = self.provider_schema_paths[self.get_provider_key(provider)]
        if not os.path.exists(schema_path):
            return {}
        with open(schema_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_docs_content(self, provider: str | None = None):
        docs_content_path = self.provider_docs_content_paths[self.get_provider_key(provider)]
        if not os.path.exists(docs_content_path):
            return {}
        with open(docs_content_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def normalize_endpoint(self, endpoint: str):
        if not endpoint:
            return endpoint
        return endpoint if endpoint.startswith("/api/") else f"/api/{endpoint.lstrip('/')}"

    def extract_endpoint_from_query(self, query: str, provider: str | None = None):
        match = re.search(r"(/api/[a-zA-Z0-9_/-]+)", query.lower())
        if match:
            return match.group(1)

        lower_query = query.lower()
        schemas = self.load_schemas(provider)
        normalized_query = re.sub(r"[^a-z0-9]+", " ", lower_query).strip()

        alias_candidates = []
        for endpoint, schema in schemas.items():
            aliases = schema.get("aliases", [])
            for alias in aliases:
                alias_lower = alias.lower().strip()
                if alias_lower and alias_lower in lower_query:
                    alias_candidates.append((len(alias_lower), endpoint))

        endpoint_map = self.provider_endpoint_maps.get(self.get_provider_key(provider), {})
        for key, value in endpoint_map.items():
            key_lower = key.lower().strip()
            if key_lower and key_lower in lower_query:
                alias_candidates.append((len(key_lower), value))

        if alias_candidates:
            alias_candidates.sort(key=lambda item: item[0], reverse=True)
            return alias_candidates[0][1]

        for endpoint, schema in schemas.items():
            display_name = (schema.get("display_name") or "").strip().lower()
            if display_name and display_name.replace(".", "").replace("-", " ") in normalized_query:
                return endpoint

        for endpoint in sorted(schemas.keys()):
            endpoint_label = endpoint.replace("/api/", "").replace("_", " ").replace("-", " ")
            if endpoint_label in normalized_query:
                return endpoint
        return None

    def detect_code_language(self, query: str):
        query_lower = query.lower()

        # 1. Check for explicit language names FIRST to allow overrides
        if "php" in query_lower:
            return "php"
        if "node js" in query_lower or "nodejs" in query_lower:
            return "nodejs"
        if "javascript" in query_lower or "js " in f"{query_lower} ":
            return "javascript"
        if "python" in query_lower:
            return "python"
        
        # 2. Check for library-specific keywords SECOND
        if "requests" in query_lower:
            return "python"
        if "axios" in query_lower or "fetch" in query_lower:
            return "nodejs"
        if "curl" in query_lower:
            return "php"

        return "php" # Default

    def is_code_request(self, query: str):
        query_lower = query.lower()
        return any(word in query_lower for word in ["php", "curl", "code", "example", "python", "node js", "javascript"])

    def is_schema_request(self, query: str):
        query_lower = query.lower()
        return any(word in query_lower for word in ["field", "parameter", "request body"])

    def is_endpoint_lookup_request(self, query: str):
        query_lower = query.lower()
        return any(phrase in query_lower for phrase in ["what endpoint", "which endpoint", "endpoint for", "api endpoint"])

    def get_schema(self, endpoint: str, provider: str | None = None):
        endpoint = self.normalize_endpoint(endpoint)
        schemas = self.load_schemas(provider)
        return schemas.get(endpoint)

    def get_documentation_content(self, endpoint: str, provider: str | None = None):
        endpoint = self.normalize_endpoint(endpoint)
        docs_content = self.load_docs_content(provider)
        return docs_content.get(endpoint)

    def is_documentation_only_endpoint(self, endpoint: str, provider: str | None = None):
        schema = self.get_schema(endpoint, provider)
        if not schema: return False
        endpoint_type = str(schema.get("type") or "").strip().lower()
        if endpoint_type == "documentation": return True
        if endpoint_type == "api": return False
        return str(schema.get("method") or "").strip().lower() in {"", "unknown"} and not schema.get("request_fields")

    def get_all_endpoints(self, provider: str | None = None):
        schemas = self.load_schemas(provider)
        return sorted(schemas.keys())

    # --- ADDED TO FIX ATTRIBUTE ERROR ---
    def get_endpoint_catalog(self, provider: str | None = None):
        provider_key = self.get_provider_key(provider)
        schemas = self.load_schemas(provider_key)
        catalog = []
        for endpoint in sorted(schemas.keys()):
            schema = schemas.get(endpoint, {})
            catalog.append({
                "endpoint": endpoint,
                "display_name": schema.get("display_name") or endpoint.replace("/api/", "").replace("_", " ").title(),
                "provider": provider_key,
                "type": schema.get("type") or ("documentation" if self.is_documentation_only_endpoint(endpoint, provider_key) else "api"),
            })
        return catalog

    def get_endpoint_catalog_by_provider(self, provider: str):
        return self.get_endpoint_catalog(provider)

    def get_all_endpoints_by_provider(self, provider: str):
        return [item["endpoint"] for item in self.get_endpoint_catalog(provider)]
    # -------------------------------------

    def get_payload_template(self, endpoint: str, provider: str | None = None):
        endpoint = self.normalize_endpoint(endpoint)
        schema = self.get_schema(endpoint, provider)
        if not schema: return {}

        sample_payload = schema.get("sample_payload", {})
        provider_key = self.get_provider_key(provider)

        # FIX: Sticky.io Payload Cleaning Logic
        if provider_key == "sticky" and isinstance(sample_payload, dict):
            request_fields = schema.get("request_fields", [])
            # Filter the sample payload so only allowed request fields remain
            return {k: v for k, v in sample_payload.items() if k in request_fields}

        if provider_key == "konnective" and sample_payload and not schema.get("verified_payload", False):
            return {}
        return sample_payload if sample_payload else {field: "" for field in schema.get("request_fields", [])}

    def get_request_url(self, endpoint: str, provider: str | None = None):
        schema = self.get_schema(endpoint, provider) or {}
        if schema.get("request_url"): return schema.get("request_url")
        return f"https://YOUR_APPKEY.sticky.io{self.normalize_endpoint(endpoint)}"

    def format_code_block(self, code: str, language: str):
        return f"```{language}\n{code.strip()}\n```"

    def build_response_payload(self, **kwargs):
        content = kwargs.get("content", "")
        return {
            "answer": content, "content": content, "type": kwargs.get("response_type"),
            "endpoint": kwargs.get("endpoint"), "source": kwargs.get("source"),
            "language": kwargs.get("language")
        }

    def build_python_example(self, endpoint: str, provider: str | None = None):
        url = self.get_request_url(endpoint, provider)
        payload = self.get_payload_template(endpoint, provider)
        code = f"import requests\n\nurl = '{url}'\npayload = {json.dumps(payload, indent=4)}\nresponse = requests.post(url, json=payload)\nprint(response.text)"
        return self.format_code_block(code, "python")

    def build_code_example(self, endpoint: str, language: str, provider: str | None = None):
        if language == "python":
            return self.build_python_example(endpoint, provider)

        if language == "nodejs":
            return self.build_nodejs_example(endpoint, provider)

        if language == "javascript":
            return self.build_nodejs_example(endpoint, provider)

        return self.build_php_curl_example(endpoint, provider)
    
    def format_php_code_block(self, code: str):
        return self.format_code_block(code, "php")
    
    def build_php_curl_example(self, endpoint: str, provider: str | None = None):
        endpoint = self.normalize_endpoint(endpoint)
        schema = self.get_schema(endpoint, provider) or {}
        method = str(schema.get("method") or "POST").upper()
        url = self.get_request_url(endpoint, provider)
        payload_template = self.get_payload_template(endpoint, provider)

        if provider == "konnective" and method == "POST" and not payload_template:
            return None

        if provider == "konnective" and method == "POST" and payload_template:
            payload_lines = []
            for field, value in payload_template.items():
                payload_lines.append(f'    "{field}" => "{value}",')

            php_code = (
                "<?php\n\n"
                "$params = [\n"
                + "\n".join(payload_lines)
                + "\n];\n\n"
                f'$url = "{url}?" . http_build_query($params);\n\n'
                "$ch = curl_init();\n\n"
                "curl_setopt_array($ch, [\n"
                "    CURLOPT_URL => $url,\n"
                "    CURLOPT_RETURNTRANSFER => true,\n"
                "    CURLOPT_CUSTOMREQUEST => \"POST\",\n"
                "]);\n\n"
                "$response = curl_exec($ch);\n"
                "curl_close($ch);\n\n"
                "echo $response;\n"
                "?>"
            )
            return self.format_php_code_block(php_code)

        if method == "GET" and not payload_template:
            php_code = (
                "<?php\n\n"
                "$params = [\n"
                '    "loginId" => "YOUR_LOGIN_ID",\n'
                '    "password" => "YOUR_PASSWORD",\n'
                "];\n\n"
                f'$url = "{url}?" . http_build_query($params);\n\n'
                "$ch = curl_init();\n\n"
                "curl_setopt_array($ch, [\n"
                "    CURLOPT_URL => $url,\n"
                "    CURLOPT_RETURNTRANSFER => true,\n"
                '    CURLOPT_CUSTOMREQUEST => "GET",\n'
                "]);\n\n"
                "$response = curl_exec($ch);\n"
                "curl_close($ch);\n\n"
                "echo $response;\n"
                "?>"
            )
            return self.format_php_code_block(php_code)

        if not payload_template:
            return None

        payload_lines = []
        for field, value in payload_template.items():
            payload_lines.append(f'    "{field}" => "{value}",')

        php_code = (
            "<?php\n\n"
            f'$url = "{url}";\n\n'
            "$payload = [\n"
            + "\n".join(payload_lines)
            + "\n];\n\n"
            "$ch = curl_init();\n\n"
            "curl_setopt_array($ch, [\n"
            "    CURLOPT_URL => $url,\n"
            "    CURLOPT_RETURNTRANSFER => true,\n"
            f"    CURLOPT_CUSTOMREQUEST => \"{method}\",\n"
            "    CURLOPT_POSTFIELDS => json_encode($payload),\n"
            "    CURLOPT_HTTPHEADER => [\n"
            '        "Content-Type: application/json",\n'
            '        "Authorization: Basic " . base64_encode("USERNAME:PASSWORD")\n'
            "    ],\n"
            "]);\n\n"
            "$response = curl_exec($ch);\n"
            "curl_close($ch);\n\n"
            "echo $response;\n"
            "?>"
        )

        return self.format_php_code_block(php_code)
    
    def build_nodejs_example(self, endpoint: str, provider: str | None = None):
        endpoint = self.normalize_endpoint(endpoint)
        schema = self.get_schema(endpoint, provider) or {}
        method = str(schema.get("method") or "POST").upper()
        url = self.get_request_url(endpoint, provider)
        payload_template = self.get_payload_template(endpoint, provider)

        if provider == "konnective" and method == "POST" and not payload_template:
            return None

        if provider == "konnective" and method == "POST" and payload_template:
            payload_json = json.dumps(payload_template, indent=2)
            node_code = (
                "const axios = require(\"axios\");\n\n"
                f'const url = "{url}";\n\n'
                f"const payload = {payload_json};\n\n"
                "axios.post(url, null, { params: payload })\n"
                ".then((response) => {\n"
                "  console.log(response.data);\n"
                "})\n"
                ".catch((error) => {\n"
                "  console.error(error.response?.data || error.message);\n"
                "});"
            )
            return self.format_code_block(node_code, "javascript")

        if method == "GET" and not payload_template:
            node_code = (
                "const axios = require(\"axios\");\n\n"
                f'const url = "{url}";\n\n'
                "const params = {\n"
                '  loginId: "YOUR_LOGIN_ID",\n'
                '  password: "YOUR_PASSWORD"\n'
                "};\n\n"
                "axios.get(url, { params })\n"
                ".then((response) => {\n"
                "  console.log(response.data);\n"
                "})\n"
                ".catch((error) => {\n"
                "  console.error(error.response?.data || error.message);\n"
                "});"
            )
            return self.format_code_block(node_code, "javascript")

        if not payload_template:
            return None

        payload_json = json.dumps(payload_template, indent=2)
        node_code = (
            "const axios = require(\"axios\");\n\n"
            f'const url = "{url}";\n\n'
            f"const payload = {payload_json};\n\n"
            f"axios({{ method: \"{method}\", url, data: payload, headers: {{\n"
            '    "Content-Type": "application/json",\n'
            '    "Authorization": "Basic " + Buffer.from("USERNAME:PASSWORD").toString("base64")\n'
            "  } }})\n"
            ".then((response) => {\n"
            "  console.log(response.data);\n"
            "})\n"
            ".catch((error) => {\n"
            "  console.error(error.response?.data || error.message);\n"
            "});"
        )

        return self.format_code_block(node_code, "javascript")

    def build_python_example(self, endpoint: str, provider: str | None = None):
        endpoint = self.normalize_endpoint(endpoint)
        schema = self.get_schema(endpoint, provider) or {}
        method = str(schema.get("method") or "POST").upper()
        url = self.get_request_url(endpoint, provider)
        payload_template = self.get_payload_template(endpoint, provider)

        if provider == "konnective" and method == "POST" and not payload_template:
            return None

        if provider == "konnective" and method == "POST" and payload_template:
            payload_json = json.dumps(payload_template, indent=4)
            python_code = (
                "import requests\n\n"
                f'url = "{url}"\n\n'
                f"payload = {payload_json}\n\n"
                "response = requests.post(url, params=payload)\n"
                "print(response.text)\n"
            )
            return self.format_code_block(python_code, "python")

        if method == "GET" and not payload_template:
            python_code = (
                "import requests\n\n"
                f'url = "{url}"\n\n'
                "params = {\n"
                '    "loginId": "YOUR_LOGIN_ID",\n'
                '    "password": "YOUR_PASSWORD"\n'
                "}\n\n"
                "response = requests.get(url, params=params)\n"
                "print(response.text)\n"
            )
            return self.format_code_block(python_code, "python")

        if not payload_template:
            return None

        payload_json = json.dumps(payload_template, indent=4)
        python_code = (
            "import base64\n\n"
            "import requests\n\n"
            f'url = "{url}"\n\n'
            f"payload = {payload_json}\n\n"
            "credentials = base64.b64encode(b\"USERNAME:PASSWORD\").decode(\"utf-8\")\n"
            "headers = {\n"
            '    "Content-Type": "application/json",\n'
            '    "Authorization": f"Basic {credentials}"\n'
            "}\n\n"
            f"response = requests.request(\"{method}\", url, json=payload, headers=headers)\n"
            "print(response.text)\n"
        )

        return self.format_code_block(python_code, "python")

    def get_structured_query_payload(self, query: str, provider: str | None = None):
        endpoint = self.extract_endpoint_from_query(query, provider)
        if not endpoint:
            return None

        schema = self.get_schema(endpoint, provider)
        if not schema:
            return None

        source = schema.get("source")

        # ... (keep your existing lookup and documentation-only logic) ...

        if self.is_code_request(query):
            language = self.detect_code_language(query)
            
            # CRITICAL: If the user provided a payload in the query, 
            # we should use THAT instead of the generic template.
            code_content = self.build_code_example(endpoint, language, provider)
            
            return self.build_response_payload(
                content=code_content,
                response_type="code",
                endpoint=endpoint,
                source=source,
                language=language,
                example_origin="generated_from_schema",
            )

        return None

    def answer_structured_query(self, query: str):
        payload = self.get_structured_query_payload(query)
        return payload.get("content") if payload else None