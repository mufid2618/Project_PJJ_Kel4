from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]

def config():
    return json.loads((ROOT / 'config/project.json').read_text(encoding='utf-8'))

def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False), encoding='utf-8')
