import json
import os

BASE_PATH = "app/knowledge/sticky"

def load_endpoint(endpoint):
    for root, _, files in os.walk(BASE_PATH):
        for file in files:
            if file == f"{endpoint}.json":
                with open(os.path.join(root, file), "r") as f:
                    return json.load(f)
    return None