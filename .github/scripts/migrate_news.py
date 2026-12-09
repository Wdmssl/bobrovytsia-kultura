"""
Перенесення новин відділу культури з сайту громади на сайт відділу.

Для кожної новини з content/news.json, у якої посилання веде на bobrovycka-gromada.gov.ua
і ще немає повного тексту:
  • копіює текст новини як є (абзаци, списки, жирний/курсив, посилання);
  • зберігає до 4 фото з галереї новини (uploads/news/<id>/), стиснені як решта фото сайту;
  • записує, скільки всього фото в галереї, щоб на сайті була кнопка на повну галерею.
Звіт: .github/migrate-news.md. Можна запускати повторно — перенесені новини пропускаються.
"""
import html
import json
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from bs4 import BeautifulSoup, NavigableString, Tag

NEWS = "content/news.json"
OUT = "uploads/news"
REPORT = ".github/migrate-news.md"
SAMPLE = ".github/migrate-sample.html"
MAX_GALLERY = 4
MAX_SIDE, QUALITY = 1600, 82
UA = "Mozilla/5.0 (Bobrovytsia culture department site migration)"
GALLERY_RE = re.compile(r"https://rada\.info/upload/users_files/\d+/gallery/large/[^\"'\s)]+?\.(?:jpe?g|png|webp)", re.I)
ALLOWED = {"p", "br", "strong", "b", "em", "i", "u", "ul", "ol", "li", "a", "h2", "h3", "h4", "blockquote"}
report = []


def log(s):
    print(s)
    report.append(s)


def fetch(url, binary=False):
    url = urllib.parse.quote(url, safe=":/?&=%#+,;@~")   # кирилиця в назвах файлів
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    return data if binary else data.decode("utf-8", errors="replace")


def text_len(el):
    return len(re.sub(r"\s+", " ", el.get_text(" ", strip=True)))


def link_density(el):
    t = text_len(el) or 1
    return sum(text_len(a) for a in el.find_all("a")) / t


def find_body(soup, title):
    """Текст новини на платформі сайту громади: блок main#main_content без заголовка,
    рядка з датою/переглядами та галереї. Якщо такого блоку немає — пошук за щільністю тексту."""
    main = soup.find("main", id="main_content")
    if main:
        for bad in main.find_all(["h1", "script", "style", "noscript", "iframe", "form"]):
            bad.decompose()
        drop = [d for d in main.find_all("div")
                if re.search(r"\b(row|clearfix|gallery|one_news_\w+|one_album)\b", " ".join(d.get("class") or []))]
        for d in drop:
            if not getattr(d, "decomposed", False):
                d.decompose()
        if text_len(main) >= 40:
            return main
    for bad in soup.select("script,style,noscript,iframe,form,nav,header,footer"):
        bad.decompose()
    best, best_score = None, 0
    for el in soup.find_all(["div", "article", "section", "td"]):
        cls = " ".join(el.get("class", [])) + " " + (el.get("id") or "")
        if re.search(r"menu|sidebar|footer|header|share|banner|breadcrumb|comment|social|partners|widget", cls, re.I):
            continue
        n = text_len(el)
        if n < 80 or link_density(el) > 0.35:
            continue
        # перевага блокам з абзацами, а не обгорткам усієї сторінки
        paras = sum(text_len(p) for p in el.find_all(["p", "li"], recursive=True))
        direct = sum(text_len(c) for c in el.children if isinstance(c, Tag) and c.name in ("p", "ul", "ol", "blockquote")) \
            + sum(len(str(c).strip()) for c in el.children if isinstance(c, NavigableString))
        score = direct * 3 + paras - n * 0.5
        if score > best_score:
            best, best_score = el, score
    return best


def clean(el, title):
    """Залишає лише безпечну розмітку тексту."""
    out = []

    def walk(node):
        if isinstance(node, NavigableString):
            out.append(html.escape(str(node)))
            return
        if not isinstance(node, Tag):
            return
        name = node.name
        if name in ("img", "figure", "script", "style", "button", "svg"):
            return
        cls = " ".join(node.get("class", [])) + " " + (node.get("id") or "")
        if re.search(r"share|social|gallery|likes|banner|breadcrumb|date|views", cls, re.I):
            return
        if name == "a":
            href = node.get("href", "")
            inner = "".join(_render(c) for c in node.children)
            if href.startswith("http") and "gallery" not in href and not re.search(r"\.(jpe?g|png|webp)$", href, re.I):
                out.append(f'<a href="{html.escape(href)}" target="_blank" rel="noopener">{inner}</a>')
            else:
                out.append(inner)
            return
        if name in ALLOWED:
            tag = "h3" if name in ("h2", "h3", "h4") else ("strong" if name == "b" else ("em" if name == "i" else name))
            if tag == "br":
                out.append("<br>")
                return
            out.append(f"<{tag}>")
            for c in node.children:
                walk(c)
            out.append(f"</{tag}>")
        else:
            block = name in ("div", "section", "article", "span") and name != "span"
            for c in node.children:
                walk(c)
            if block:
                out.append("<br>")

    def _render(n):
        saved = len(out)
        walk(n)
        s = "".join(out[saved:])
        del out[saved:]
        return s

    for c in el.children:
        walk(c)
    s = "".join(out)
    s = re.sub(r"(\s*<br>\s*){3,}", "<br><br>", s)
    s = re.sub(r"<(p|strong|em|u|li|h3)>\s*</\1>", "", s)
    # текст без <p>: ділимо на абзаци за подвійними переносами
    if "<p>" not in s:
        parts = [p.strip() for p in re.split(r"(?:\s*<br>\s*){2,}", s) if p.strip()]
        s = "".join(f"<p>{p}</p>" for p in parts)
    # прибираємо заголовок, якщо він продубльований на початку
    t = html.escape(title)
    s = re.sub(r"^\s*(<p>)?\s*(<strong>)?\s*" + re.escape(t) + r"\s*(</strong>)?\s*(</p>|<br>)?", "", s)
    s = re.sub(r"(<p>\s*)?(<a [^>]*>)?\s*«?\s*повернутися до розділу[^<]*(</a>)?\s*(</p>|<br>)?", "", s, flags=re.I)
    s = re.sub(r"^(\s*<br>)+|(<br>\s*)+$", "", s).strip()
    return s


def save_photo(url, path):
    if os.path.exists(path):
        return True
    try:
        from PIL import Image, ImageOps
        fd, tmp = tempfile.mkstemp(suffix=".img")
        os.close(fd)
        with open(tmp, "wb") as f:
            f.write(fetch(url, binary=True))
        with Image.open(tmp) as im:
            im = ImageOps.exif_transpose(im)
            if max(im.size) > MAX_SIDE:
                im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
            if im.mode not in ("RGB", "L"):
                im = im.convert("RGB")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            im.save(path, "JPEG", quality=QUALITY, optimize=True, progressive=True)
        os.remove(tmp)
        return True
    except Exception as e:
        log(f"  ⚠️ фото не збережено {url}: {e}")
        return False


def main():
    limit = int(os.environ.get("LIMIT", "0") or 0)
    with open(NEWS, encoding="utf-8") as f:
        data = json.load(f)
    items = data["items"] if isinstance(data, dict) else data
    todo = [n for n in items if "bobrovycka-gromada.gov.ua" in (n.get("link") or "")
            and (not n.get("body")
                 or len(n.get("gallery") or []) < min(MAX_GALLERY, n.get("photos_total") or 0))]
    if limit:
        todo = todo[:limit]
    log(f"До перенесення: {len(todo)} новин.\n")
    done = failed = 0
    for k, n in enumerate(todo):
        url = n["link"]
        nid = re.search(r"/news/(\d+)", url)
        nid = nid.group(1) if nid else str(k)
        try:
            page = fetch(url)
        except Exception as e:
            log(f"- ❌ {n['date']} · {n['title']}: не відкрилась ({e})")
            failed += 1
            continue
        if k == 0:
            os.makedirs(os.path.dirname(SAMPLE), exist_ok=True)
            open(SAMPLE, "w", encoding="utf-8").write(page)
        soup = BeautifulSoup(page, "html.parser")
        gallery = list(dict.fromkeys(GALLERY_RE.findall(page)))
        body_el = find_body(soup, n["title"])
        body = clean(body_el, n["title"]) if body_el else ""
        plain = re.sub(r"<[^>]+>", " ", body)
        if len(plain.strip()) < 60:
            log(f"- ⚠️ {n['date']} · {n['title']}: текст не знайдено, лишаю посилання")
            failed += 1
            time.sleep(1)
            continue
        local = []
        for i, g in enumerate(gallery[:MAX_GALLERY]):
            path = f"{OUT}/{nid}/{i + 1}.jpg"
            if save_photo(g, path):
                local.append(path)
        n["body"] = body
        n["gallery"] = local
        n["photos_total"] = len(gallery)
        n["source"] = "gromada"
        done += 1
        chars = len(re.sub(r"\s+", " ", plain).strip())
        log(f"- ✅ {n['date']} · {n['title']} — {chars} знаків, фото {len(local)}/{len(gallery)}")
        time.sleep(1)   # не навантажуємо сайт громади
    with open(NEWS, "w", encoding="utf-8") as f:
        json.dump({"items": items}, f, ensure_ascii=False, indent=1)
    log(f"\nПеренесено: {done}. Не вдалося: {failed}.")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(f"# Перенесення новин з сайту громади\n\nЗапуск: {stamp}\n\n" + "\n".join(report) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
