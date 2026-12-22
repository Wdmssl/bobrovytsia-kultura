"""
Імпорт дописів зі сторінки «Відділ культури» у Facebook в новини сайту.

• Бере нові дописи через Graph API (потрібні секрети FB_PAGE_ID і FB_PAGE_TOKEN).
• Кожен допис стає новиною в content/news.json: повний текст, дата, посилання на допис.
• Зберігає на сайті лише одне фото-обкладинку (uploads/fb/), стиснене так само,
  як інші фото сайту. Галереї та відео лишаються у Facebook — на сайті є посилання.
• Не дублює: пропускає вже імпортовані дописи і ті, що вже є серед новин сайту громади.
• Звіт пише в .github/facebook-import.md.
"""
import html
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API = "https://graph.facebook.com/v24.0"
NEWS = "content/news.json"
IMG_DIR = "uploads/fb"
REPORT = ".github/facebook-import.md"
MAX_SIDE, QUALITY = 1600, 82          # як у решти фото сайту
MAX_PAGES = int(os.environ.get("FB_MAX_PAGES", "4"))   # по 25 дописів; для першого імпорту можна більше
BACKFILL = os.environ.get("FB_BACKFILL", "") in ("1", "true", "yes")  # переглянути й старіші дописи, не зупиняючись на вже імпортованих

PAGE_ID = os.environ.get("FB_PAGE_ID", "").strip()
TOKEN = os.environ.get("FB_PAGE_TOKEN", "").strip()
report = []


def log(s):
    print(s)
    report.append(s)


def save_report():
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(f"# Імпорт з Facebook\n\nОстанній запуск: {stamp}\n\n" + "\n".join(report) + "\n")


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "kultura-bobrovytsia-site"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def norm(t):
    return re.sub(r"[^0-9a-zа-яіїєґ]+", "", (t or "").lower())[:40]


def shorten(t, n=230):
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) <= n:
        return t
    cut = t[:n].rsplit(" ", 1)[0]
    return cut.rstrip(",.;:–— ") + "…"


def make_title(msg):
    for line in msg.splitlines():
        line = re.sub(r"#\S+", "", line).strip(" \t-–—•*")
        if len(line) >= 8:
            return shorten(line, 120)
    return ""


def to_html(msg):
    paras = [p.strip() for p in re.split(r"\n\s*\n", msg) if p.strip()]
    return "".join("<p>" + html.escape(p).replace("\n", "<br>") + "</p>" for p in paras)


def category(text):
    low = text.lower()
    rules = [
        ("Благодійність", r"зсу|захисник|благодійн|ярмар|гривень"),
        ("Бібліотеки", r"бібліотек|книг|читан"),
        ("Школа мистецтв", r"школ\w* мистецтв|спалах|золоті струни"),
        ("Музеї та спадщина", r"музе|палац|катеринич|тичин"),
        ("Будинки культури", r"будин\w* культури|клуб|сбк|центр культури|будинок фольклору"),
        ("Перемоги та фестивалі", r"гран-прі|перемог|нагород|конкурс|фестивал|ансамбл|колектив|хор"),
    ]
    for name, rx in rules:
        if re.search(rx, low):
            return name
    return "Події"


def save_cover(url, post_id):
    os.makedirs(IMG_DIR, exist_ok=True)
    local = f"{IMG_DIR}/{post_id.replace('_', '-')}.jpg"
    if os.path.exists(local):
        return local
    try:
        from PIL import Image, ImageOps
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        fd, tmp = tempfile.mkstemp(suffix=".img")
        os.close(fd)
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        with Image.open(tmp) as im:
            im = ImageOps.exif_transpose(im)
            if max(im.size) > MAX_SIDE:
                im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
            if im.mode not in ("RGB", "L"):
                im = im.convert("RGB")
            im.save(local, "JPEG", quality=QUALITY, optimize=True, progressive=True)
        os.remove(tmp)
        return local
    except Exception as e:
        log(f"- ⚠️ обкладинку не збережено ({post_id}): {e}")
        return ""


def has_video(post):
    for a in (post.get("attachments") or {}).get("data", []):
        if "video" in (a.get("media_type") or "") or "video" in (a.get("type") or ""):
            return True
        for s in (a.get("subattachments") or {}).get("data", []):
            if "video" in (s.get("media_type") or "") or "video" in (s.get("type") or ""):
                return True
    return False


def media_count(post):
    n = 0
    for a in (post.get("attachments") or {}).get("data", []):
        subs = (a.get("subattachments") or {}).get("data", [])
        n += len(subs) if subs else 1
    return n


def main():
    if not PAGE_ID or not TOKEN:
        log("Секрети FB_PAGE_ID і FB_PAGE_TOKEN ще не додані — імпорт пропущено.")
        save_report()
        return 0

    with open(NEWS, encoding="utf-8") as f:
        data = json.load(f)
    items = data if isinstance(data, list) else data.get("items", [])
    known_fb = {n.get("fb_id") for n in items if n.get("fb_id")}
    known_keys = {(n.get("date"), norm(n.get("title"))) for n in items}
    known_titles = {norm(n.get("title")) for n in items}

    fields = ("id,message,created_time,full_picture,permalink_url,status_type,parent_id,"
              "attachments{media_type,type,title,description,url,target,media,subattachments.limit(30){media_type,type,media}}")
    url = (f"{API}/{urllib.parse.quote(PAGE_ID)}/published_posts?fields={urllib.parse.quote(fields, safe='{}(),.')}"
           f"&limit=25&access_token={urllib.parse.quote(TOKEN)}")
    added, pages = [], 0
    try:
        while url and pages < MAX_PAGES:
            page = get_json(url)
            pages += 1
            stop = False
            for p in page.get("data", []):
                pid = p.get("id", "")
                if pages == 1:   # діагностика: що саме віддає Facebook на першій сторінці
                    log(f"  · {(p.get('created_time') or '')[:16]} {pid} тип={p.get('status_type')}"
                        f"{' репост' if p.get('parent_id') else ''}{' вже-є' if pid in known_fb else ''}"
                        f" «{(p.get('message') or '')[:50].replace(chr(10), ' ')}»")
                    if not (p.get('message') or '').strip():
                        log("    вкладення: " + json.dumps(p.get("attachments"), ensure_ascii=False)[:700])
                if pid in known_fb:
                    if BACKFILL:
                        continue
                    stop = True          # далі лише старіші, вже імпортовані
                    break
                if p.get("parent_id") or p.get("status_type") == "shared_story" and not (p.get("message") or "").strip():
                    continue             # репости з інших сторінок не беремо
                msg = (p.get("message") or "").strip()
                date = (p.get("created_time") or "")[:10]
                no_text = len(msg) < 20
                if no_text:
                    # допис без тексту (лише фото чи відео): назва — з підпису вкладення або загальна
                    att = ((p.get("attachments") or {}).get("data") or [{}])[0]
                    att_title = (att.get("title") or "").strip()
                    if re.search(r"(?i)фото з хронолог|timeline photos|mobile uploads|завантаження з моб|cover photos|обкладинк", att_title):
                        att_title = ""
                    vid = has_video(p)
                    title = shorten(msg or att_title, 120) if (msg or att_title) else ("Відео з життя громади" if vid else "Фото з життя громади")
                    summary = shorten((att.get("description") or "").strip()) or ("Дивіться відео у Facebook." if vid else "Фото з подій у закладах культури громади.")
                    cover = save_cover(p["full_picture"], pid) if p.get("full_picture") else ""
                    if not cover and not msg:
                        continue         # ні тексту, ні фото — показувати нічого
                    added.append({
                        "date": date, "title": title, "category": "Події", "summary": summary,
                        "image": cover, "body": "",
                        "link": p.get("permalink_url") or f"https://www.facebook.com/{pid}",
                        "source": "facebook", "fb_id": pid, "video": vid, "media": media_count(p), "no_text": True,
                    })
                    log(f"- 🖼 {date} · {title} (без тексту)")
                    continue
                title = make_title(msg) or f"Новина від {date}"
                if (date, norm(title)) in known_keys or norm(title) in known_titles:
                    log(f"- ↔️ вже є на сайті: {date} · {title}")
                    continue
                cover = save_cover(p["full_picture"], pid) if p.get("full_picture") else ""
                body_msg = msg
                if body_msg.startswith(title.rstrip("…")):
                    body_msg = body_msg[len(title.rstrip("…")):].lstrip(" .!\n")
                added.append({
                    "date": date,
                    "title": title,
                    "category": category(msg),
                    "summary": shorten(body_msg or msg),
                    "image": cover,
                    "body": to_html(body_msg or msg),
                    "link": p.get("permalink_url") or f"https://www.facebook.com/{pid}",
                    "source": "facebook",
                    "fb_id": pid,
                    "video": has_video(p),
                    "media": media_count(p),
                })
                known_titles.add(norm(title))
                log(f"- ✅ {date} · {title}")
            if stop:
                break
            url = (page.get("paging") or {}).get("next")
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:400]
        log(f"❌ Facebook відповів помилкою {e.code}: {detail}")
        log("Перевірте, що FB_PAGE_TOKEN — це ключ саме сторінки, з дозволом pages_read_engagement.")
        save_report()
        return 1

    if added:
        items = added + items
        items.sort(key=lambda n: n.get("date", ""), reverse=True)
        with open(NEWS, "w", encoding="utf-8") as f:
            json.dump({"items": items}, f, ensure_ascii=False, indent=1)
    log(f"\nНових дописів додано: {len(added)}. Переглянуто сторінок API: {pages}.")
    save_report()
    return 0


if __name__ == "__main__":
    sys.exit(main())
