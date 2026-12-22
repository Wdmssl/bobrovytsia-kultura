# Сайт відділу культури та туризму Бобровицької міської ради

Сайт: https://wdmssl.github.io/bobrovytsia-kultura/ (GitHub Pages).

## Як редагувати
Новини та привітання редагуються через адмін-панель **Pages CMS**:
https://app.pagescms.org → увійти через GitHub → вибрати цей репозиторій.

- `content/news.json` — новини (дописи з Facebook додаються самі щогодини)
- `content/holidays.json` — свята й тексти привітань
- `uploads/` — фото (стискаються автоматично після завантаження)
- Сторінки сайту (кожен розділ — окремий файл):
  - `index.html` — головна (банер, свіжі новини, розділи)
  - `pro-viddil.html`, `zaklady.html`, `kolektyvy.html`, `festyvali.html`, `novyny.html`,
    `turyzm.html`, `istoriya.html`, `foto.html`, `kontakty.html`
  - шапка й підвал однакові в усіх 10 файлах: якщо міняєте меню — міняйте в кожному
- `assets/site.css` — оформлення, `assets/site.js` — новини, привітання, галерея

## Автоматика (папка `.github/`)
- **Новини з Facebook** — щогодини забирає нові дописи сторінки (секрети `FB_PAGE_ID`, `FB_PAGE_TOKEN`)
- **Фото сайту** — стискає фото до 1600 px, якість 82, прибирає метадані
- **Перенесення новин** — переносить новини відділу з сайту громади
- `scripts/build_news_index.py` — готує `content/news-latest.json` (9 свіжих новин для швидкого завантаження)
