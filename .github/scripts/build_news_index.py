"""
Готує content/news-latest.json — 9 свіжих новин і перелік категорій,
щоб головна сторінка не завантажувала весь архів (content/news.json) одразу.
Запускається після кожного оновлення новин.
"""
import json
import re

SRC, OUT, LATEST = "content/news.json", "content/news-latest.json", 9


def news_id(n):
    if n.get("fb_id"):
        return "fb" + n["fb_id"].split("_")[-1]
    m = re.search(r"/news/(\d+)", n.get("link") or "")
    if m:
        return "g" + m.group(1)
    return "n" + re.sub(r"\D", "", n.get("date", "")) + str(abs(hash(n.get("title", ""))) % 10000)


with open(SRC, encoding="utf-8") as f:
    data = json.load(f)
items = data["items"] if isinstance(data, dict) else data
changed = False
for n in items:
    nid = news_id(n)
    if n.get("id") != nid:
        n["id"] = nid
        changed = True
if changed:
    with open(SRC, "w", encoding="utf-8") as f:
        json.dump({"items": items}, f, ensure_ascii=False, indent=1)

visible = sorted([n for n in items if not n.get("hidden")], key=lambda n: n.get("date", ""), reverse=True)
cats = []
for n in visible:
    if n.get("category") and n["category"] not in cats:
        cats.append(n["category"])
with open(OUT, "w", encoding="utf-8") as f:
    json.dump({"total": len(visible), "categories": cats, "items": visible[:LATEST]}, f, ensure_ascii=False)
print(f"news-latest.json: {min(LATEST, len(visible))} із {len(visible)} новин, категорій: {len(cats)}")
