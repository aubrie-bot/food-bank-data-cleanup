"""Render docs/index.html (a self-contained dashboard) from data/clean/summary.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "data" / "clean" / "summary.json").read_text())
TEMPLATE = (ROOT / "scripts" / "dashboard_template.html").read_text()
html = TEMPLATE.replace("/*__DATA__*/null", json.dumps(S))
(ROOT / "docs" / "index.html").write_text(html)
print("Wrote docs/index.html")
