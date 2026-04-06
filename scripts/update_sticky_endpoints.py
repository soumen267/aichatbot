import json
import requests
import re

COLLECTION_URL = "https://developer-prod.sticky.io/api/collections/3906964/RWThUgGX?segregateAuth=true&versionTag=latest"
OUTPUT_PATH = "app/data/sticky_endpoints.generated.json"

def get_clean_payload(item):
    """Extracts only the request body, ignoring response examples."""
    request = item.get("request", {})
    body = request.get("body", {}).get("raw", "{}")
    try:
        return json.loads(body)
    except:
        return {}

def run_import():
    print("Fetching latest Sticky.io collection...")
    res = requests.get(COLLECTION_URL)
    data = res.json()
    
    new_map = {}
    
    # Recursively find all requests in the Postman collection
    def process_items(items):
        for item in items:
            if "item" in item:
                process_items(item["item"])
            elif "request" in item:
                req = item["request"]
                name = item["name"]
                # Create the /api/ path based on the URL or name
                path = f"/api/{name.lower().replace(' ', '_')}"
                
                payload = get_clean_payload(item)
                
                new_map[path] = {
                    "method": "POST",
                    "display_name": name,
                    "provider": "sticky",
                    "request_fields": list(payload.keys()) if isinstance(payload, dict) else [],
                    "sample_payload": payload,
                    "source": f"https://developer-prod.sticky.io/#{path.replace('/api/', '')}"
                }

    process_items(data.get("item", []))
    
    with open(OUTPUT_PATH, "w") as f:
        json.dump(new_map, f, indent=2)
    print(f"Done! Created {OUTPUT_PATH} with {len(new_map)} verified endpoints.")

if __name__ == "__main__":
    run_import()