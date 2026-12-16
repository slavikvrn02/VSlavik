"""Build app/index.html from app/template.html by embedding data/cats_uk.json."""
import json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
cats = json.loads((root / "data/cats_uk.json").read_text())
html = (root / "app/template.html").read_text()
out = html.replace("/*CATS*/", json.dumps(cats, ensure_ascii=False).replace("<", "\\u003c"))
(root / "app/index.html").write_text(out)
print("app/index.html", len(out), "bytes")
