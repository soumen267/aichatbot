import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services.konnective_doc_loader import save_konnective_endpoint_map


if __name__ == "__main__":
    output_path, count = save_konnective_endpoint_map()
    print(f"Generated Konnective endpoint map: {output_path}")
    print(f"Total entries: {count}")
