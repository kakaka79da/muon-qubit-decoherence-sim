from __future__ import annotations

import argparse
from pathlib import Path

import markdown


def convert_md(source: Path, output: Path) -> None:
    text = source.read_text(encoding="utf-8")
    html_body = markdown.markdown(text, extensions=["tables", "fenced_code"])

    title = source.stem.replace("_", " ").title()
    css = """
    body { font-family: -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif;
      margin: 2rem auto; max-width: 960px; line-height: 1.6; padding: 0 1rem; }
    pre { background: #111827; color: #f3f4f6; padding: 0.8rem;
      overflow-x: auto; border-radius: 0.4rem; }
    code { background: #f3f4f6; padding: 0.1rem 0.2rem; border-radius: 0.2rem; }
    table { border-collapse: collapse; width: 100%; }
    th, td { border: 1px solid #e5e7eb; padding: 0.4rem; text-align: left; }
    """

    html = f"""<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
  <title>{title}</title>
  <style>
{css}
  </style>
</head>
<body>
{html_body}
</body>
</html>
"""

    output.write_text(html, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="docs")
    parser.add_argument("--output", default="site")
    args = parser.parse_args()

    src = Path(args.source)
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)

    for md in src.glob("*.md"):
        convert_md(md, out / f"{md.stem}.html")

    index_src = src / "index.md"
    if index_src.exists():
        convert_md(index_src, out / "index.html")


if __name__ == "__main__":
    main()
