"""Run python tools/build_timeline.py with Markdown and beautifulsoup4 installed."""
from pathlib import Path
import re
from urllib.parse import unquote

from bs4 import BeautifulSoup
import markdown

root = Path(__file__).resolve().parents[1]
source = root / "世界库/14-完整时间线.md"
content = source.read_text(encoding="utf8")
html = markdown.markdown(content[content.index("## 一、"):], extensions=["tables", "fenced_code"])
doc = BeautifulSoup(html, "html.parser")
for link in doc.select("a"):
    path = source.parent / unquote(link["href"])
    if not path.is_file():
        raise FileNotFoundError(path)

# Old three-column tables use different column orders for sources, people and acts.
for table in doc.select("table"):
    first = table.th.text
    articles = []
    for row in table.select("tbody tr"):
        cells = [cell.decode_contents() for cell in row.select("td")]
        if len(cells) == 4:
            title, when, event, result = cells
        elif first == "#":
            number, event, when = cells
            title, result = number.zfill(2), ""
        elif first == "幕":
            title, event, result = cells
            when = ""
        else:
            title, when, event = cells
            result = ""
        note = f'<div class="outcome">{result}</div>' if result else ""
        articles.append(f'<article><div class="meta"><b>{title}</b> {when}</div>'
                        f'<div>{event}</div>{note}</article>')
    table.replace_with(BeautifulSoup("\n".join(articles), "html.parser"))

links, body = [], []
for element in doc.find_all(recursive=False):
    if element.name == "hr":
        continue
    if element.name in ("h2", "h3", "h4"):
        title = element.get_text()
        anchor = re.sub(r"[^\w]+", "-", title).strip("-")
        element["id"] = anchor
        if body:
            body.append("</section>")
        body.append("<section>")
        label = re.sub(r"（.*?）", "", title)
        links.append(f'<a class="{element.name}" href="#{anchor}">{label}</a>')
    body.append(str(element))
body.append("</section>")
template = Path(__file__).with_name("timeline.html").read_text(encoding="utf8")
output = template.replace("<!-- toc -->", "\n".join(links)).replace("<!-- entries -->", "\n".join(body))
output = re.sub(r"\[(原文[^\]]*|作者口径[^\]]*|推演|待确认)\]", r'<span class="tag">\1</span>', output)
source.with_suffix(".html").write_bytes(output.encode("utf8"))
