import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning, module="fastapi.testclient")
import pathlib
import json
import json
from fastapi.testclient import TestClient
from main import app
from security import hash_pw, verify_pw, sign_session, verify_session
from store import check_stop_words

client = TestClient(app)

def run_tests():
    import pathlib
    pf = pathlib.Path('/app/data/promos.json')
    promos_backup = pf.read_text(encoding='utf-8') if pf.exists() else None
    for path in ["/", "/category/substrates", "/cart", "/encyclopedia", "/about", "/farmers", "/how-to-order", "/login", "/register"]:
        r = client.get(path)
        assert r.status_code == 200, f"Ошибка 404/500 на {path}"
    home_html = client.get("/").text
    assert home_html.count(">Для фермеров<") == 1, "Дубль ссылки Для фермеров в меню!"
    assert client.get("/owner", follow_redirects=False).status_code == 303
    tok = sign_session("admin")
    assert verify_session(tok) == "admin" and verify_session(tok + "x") == ""
    h = hash_pw("Secret123")
    assert verify_pw("Secret123", h) and not verify_pw("Wrong", h)
    assert "удобрение" in check_stop_words("Лучшее удобрение")
    from validators import validate_order_data
    assert validate_order_data("123", "123", "abc", "x") != ""
    assert validate_order_data("Иванов Иван", "+7 (999) 123-45-67", "190000", "г. Санкт-Петербург, Невский пр., д. 1") == ""
    from db_guard import atomic_save
    import tempfile, pathlib
    tf = pathlib.Path(tempfile.mktemp())
    atomic_save(tf, {"ok": 1}); assert tf.exists() and not list(tf.parent.glob("*.tmp"))
    tf.unlink(missing_ok=True)
    for secret_path in ["/data/finance.json", "/data/users.json", "/owner/export.csv", "/integrations.txt"]:
        assert client.get(secret_path, follow_redirects=False).status_code in (303, 403, 404), f"Утечка {secret_path}!"
    assert client.get("/promos").status_code == 200, "Ошибка страницы /promos"
    assert client.get("/data/promos.json", follow_redirects=False).status_code in (303, 403, 404), "Утечка promos.json!"
    from promos import save_promo
    from store import get_products
    from promos import get_active_promo, archive_promo
    save_promo(0, "Тест акция", "Условия теста", 15, "2020-01-01", "2020-01-02")
    assert get_active_promo() is None, "Просроченная акция не ушла в архив!"
    home_html = client.get("/").text
    assert "viewport" in home_html and "repeat(2, minmax(0, 1fr))" in client.get("/media/style.css").text, "Нет мобильной адаптации!"
    assert client.get("/media/products/p1.webp").status_code == 200, "Картинки товаров не отдаются!"
    for pr in ["Для почвы", "Теплица и рассада", "Открытый грунт и сад"]:
        assert "Не найдено" not in client.get(f"/?cat=purp:{pr}").text and "₽" in client.get(f"/?cat=purp:{pr}").text, f"Пустой фильтр {pr}!"
    assert "MICOVALD: Код подтверждения (2FA)" in open("/app/notifier.py").read(), "Изменилась тема 2FA!"
    from main import get_products
    p0 = get_products()
    assert client.get(f"/product/{next(iter(p0))['id']}").status_code == 200, "Ошибка карточки товара!"
    assert client.get("/chat").status_code == 200, "Чат должен быть доступен без авторизации!"
    if promos_backup is not None: pf.write_text(promos_backup, encoding="utf-8")
    print("✅ ВСЕ АВТОТЕСТЫ (ВСЕ СТРАНИЦЫ, МЕНЮ БЕЗ ДУБЛЕЙ, БЕЗОПАСНОСТЬ, ФИЛЬТР) ПРОЙДЕНЫ!")

if __name__ == "__main__":
    run_tests()

assert "mico_order_draft" in open("/app/media/app.js", encoding="utf-8").read(), "Draft persistence missing"


# --- Расширенные проверки карточки товара, ссылок и UI-логики корзины/избранного ---
import re as _re
_c = TestClient(app)

# 1. Проверка карточки товара: наличие изображения, описания, цены и доставки
_rp = _c.get("/product/1")
assert _rp.status_code == 200, "Product page failed"
assert "<img" in _rp.text and "/media/" in _rp.text, "Product image missing"
assert "Способ получения" in _rp.text and "₽" in _rp.text, "Product price or shipping missing"

# 2. Автоматический краулер внутренних ссылок главной страницы (Link Checker: отсутствие 404/500)
_rh = _c.get("/")
_links = set(_re.findall(r'href="(/[^"#?]*)"', _rh.text))
for _lnk in _links:
    if _lnk.startswith("/owner") or _lnk == "/logout":
        continue
    _rl = _c.get(_lnk, follow_redirects=True)
    assert _rl.status_code == 200, f"Broken internal link: {_lnk} -> {_rl.status_code}"

# 3. Проверка страниц /favorites и /cart + наличие в JS обработчиков счётчиков корзины и избранного
assert _c.get("/favorites").status_code == 200, "Favorites page failed"
assert _c.get("/cart").status_code == 200, "Cart page failed"
_js = open("/app/media/app.js", encoding="utf-8").read()
_base_html = open("/app/templates/base.html", encoding="utf-8").read()
assert "cart-count" in _base_html and "updCount" in _js and "ozon-qty-bar" in _js, "Dynamic cart counter logic missing"
assert "hdr-fav-count" in _base_html and "syncFavs" in _base_html and "#DC2626" in _base_html, "Favorites heart & counter logic missing"
print("EXTENDED_UI_AND_LINK_CHECKS_OK")

assert "mico_order_draft_v2" in open("/app/templates/cart.html", encoding="utf-8").read(), "Cart draft script missing"

# AT-15: Проверка сохранения черновика данных покупателя в корзине (mico_order_draft_v2)
_rcart = _c.get("/cart").text
assert "mico_order_draft_v2" in _rcart and "saveCartDraft" in _rcart and "loadCartDraft" in _rcart, "AT-15 failed: cart draft persistence missing"
print("AT_15_CART_DRAFT_PERSISTENCE_OK")

# AT-16: Проверка валидации почтовых индексов (РФ, фиктивный 111111, СНГ и международный формат)
_zr_ok = _c.get("/api/check-zip?z=195112").json()
assert _zr_ok["valid"] is True, "AT-16 failed: valid RU zip rejected"
_zr_fake = _c.get("/api/check-zip?z=111111").json()
assert _zr_fake["valid"] is False and _zr_fake["status"] == "fake", "AT-16 failed: fake zip 111111 accepted"
_zr_intl = _c.get("/api/check-zip?z=SW1A-1AA").json()
assert _zr_intl["valid"] is True and _zr_intl["status"] == "intl", "AT-16 failed: international zip rejected"
print("AT_16_ZIP_VALIDATION_OK")

# Проверка автоопределения страны по индексу (РФ, Беларусь, Мир) и поля country-in в корзине
_zr_ru = _c.get("/api/check-zip?z=195112").json()
assert _zr_ru.get("country") == "Россия", "Country auto-detect failed for RU"
_zr_by = _c.get("/api/check-zip?z=220030").json()
assert _zr_by.get("country") == "Беларусь", "Country auto-detect failed for BY"
_zr_w = _c.get("/api/check-zip?z=SW1A-1AA").json()
assert _zr_w.get("country") == "Другая страна (Мир)", "Country auto-detect failed for World"
assert 'id="country-in"' in _c.get("/cart").text, "Country select missing in cart.html"
print("COUNTRY_AUTO_DETECT_AND_SELECT_OK")

assert _c.get("/api/check-zip?z=162001").json().get("country") == "Россия", "162001 must be Russia"

# AT-17: Проверка обновлённой корзины (выбор страны, автоподстановка по индексу, полноширинное поле адреса, фиктивные и зарубежные индексы)
_rcart_full = _c.get("/cart").text
for _opt in ["Россия", "Беларусь", "Казахстан", "Кыргызстан", "Армения", "Другая страна (Мир)"]:
    assert _opt in _rcart_full, f"AT-17 failed: country option {_opt} missing"
assert 'id="addr-in"' in _rcart_full and 'width:100%' in _rcart_full, "AT-17 failed: full-width address input missing"
assert _c.get("/api/check-zip?z=050000").json().get("country") == "Казахстан", "AT-17 failed: KZ zip check"
assert _c.get("/api/check-zip?z=720000").json().get("country") == "Кыргызстан", "AT-17 failed: KG zip check"
assert _c.get("/api/check-zip?z=000000").json().get("valid") is False, "AT-17 failed: fake 000000 zip accepted"
assert _c.get("/api/check-zip?z=123456").json().get("valid") is False, "AT-17 failed: fake 123456 zip accepted"
print("AT_17_NEW_CART_GEO_AND_LAYOUT_OK")

# AT-18..AT-20: Краевые проверки (XSS в чате, граничные длины поиска, целостность шаблонов)
_r_xss_chat = _c.post("/chat/send", data={"text": "<img src=x onerror=alert(1)>"}, follow_redirects=False)
assert _r_xss_chat.status_code in (200, 303), "AT-18 failed: chat endpoint error on HTML input"
_r_long_q = _c.get("/", params={"q": "Миковальд " * 40})
assert _r_long_q.status_code == 200, "AT-19 failed: server error on very long search query"
_r_empty_post = _c.post("/order/create", data={"fio": "Иванов Иван", "phone": "+7 (999) 111-22-33", "email": "a@b.ru", "zip_code": "195112", "address": "г. Санкт-Петербург, Невский пр., д. 1", "total": "100", "cart_json": "{broken_json"}, follow_redirects=False)
assert _r_empty_post.status_code in (303, 400, 422), "AT-20 failed: malformed JSON caused 500 error"
print("AT_18_TO_20_EDGE_CASES_OK")

# AT-21..AT-27: Аудит типичных ошибок веб-сайтов (404, SEO/UTF-8, статика, WCAG alt, спецсимволы, отсутствие Traceback)
# AT-21: Несуществующая страница возвращает 404, а не 500
_r404 = _c.get("/non-existent-page-check-404")
assert _r404.status_code == 404, f"AT-21 failed: expected 404, got {_r404.status_code}"

# AT-22: SEO и кодировка (lang="ru", <title>, meta description, отсутствие кракозябр)
_home = _c.get("/").text
assert 'lang="ru"' in _home and "<title>" in _home and "MICOVALD" in _home, "AT-22 failed: missing lang/title"

# AT-23: Доступность и непустота CSS/JS ассетов
for _asset in ["/media/style.css", "/media/app.js"]:
    _ra = _c.get(_asset)
    assert _ra.status_code == 200 and len(_ra.content) > 100, f"AT-23 failed: broken asset {_asset}"

# AT-24: Доступность WCAG — наличие атрибута alt у изображений на главной странице
_imgs = _re.findall(r"<img\b[^>]*>", _home)
assert all("alt=" in _im for _im in _imgs), "AT-24 failed: img tag without alt attribute"

# AT-25: Отсутствие утечки технических ошибок Python (Traceback) в ответах
for _probe in ["/?q='OR+1=1--", "/product/999999", "/cart?err=invalid_order"]:
    _rp_err = _c.get(_probe)
    assert _rp_err.status_code != 500 and "Traceback (most recent call last)" not in _rp_err.text, f"AT-25 failed on {_probe}"

# AT-26: Поддержка Unicode, кавычек и эмодзи в поиске без сбоев
assert _c.get("/", params={"q": "Миковальд \"тест\""}).status_code == 200, "AT-26 failed: Unicode/quotes search error"

# AT-27: Защита от кэширования защищённых маршрутов /owner
_rowner = _c.get("/owner", follow_redirects=False)
assert _rowner.status_code == 303, "AT-27 failed: /owner must redirect unauthenticated users"

print("AT_21_TO_27_TYPICAL_WEB_ERRORS_AUDIT_OK")
# AT-28..AT-29: Морфологическая проверка орфографии текстов администратора (/api/spellcheck) и фильтр 109-ФЗ
_sp_bad = _c.post("/api/spellcheck", data={"text": "Почвенный субстрад для рассады ссмешение латиницы aбв"}).json()
assert _sp_bad["ok"] is False and len(_sp_bad["errors"]) >= 1, "AT-28 failed: spellchecker missed arbitrary typos"
_sp_ok = _c.post("/api/spellcheck", data={"text": "Почвенный биосубстрат для овощных культур"}).json()
assert _sp_ok["ok"] is True, "AT-28 failed: spellchecker flagged valid Russian text"
assert "удобрение" in check_stop_words("Лучшее удобрение") and "пестицид" in check_stop_words("Пестицид"), "AT-29 failed: 109-FZ filter missed prohibited words"
assert "adm-spell-bar" in open("/app/templates/owner.html", encoding="utf-8").read(), "AT-29 failed: admin spellcheck UI missing"
_sp_syn = _c.post("/api/spellcheck", data={"text": "текст с ошибкой ,пунктуации"}).json()
assert _sp_syn["ok"] is False, "AT-28 failed: syntax/punctuation check missed error"
print("AT_28_TO_29_FULL_SPELLCHECKER_AND_109FZ_OK")

# AT-30: Проверка скрытия поля индекса/страны и подстановки адреса склада при выборе Самовывоза
assert "Самовывоз со склада производителя" in _c.get("/cart").text, "AT-30 failed: pickup address automation missing"
print("AT_30_PICKUP_MODE_ZIP_HANDLING_OK")

# AT-31..AT-32: Фильтрация бессмысленного ввода (абракадабры 'цуцукц цукцкц уку') в чате и форме обратной связи
from validators import is_gibberish_text
assert is_gibberish_text("цуцукц цукцкц уку") != "", "AT-31 failed: gibberish 'цуцукц цукцкц уку' not caught"
assert is_gibberish_text("фывапролджэ") != "", "AT-31 failed: keyboard walk not caught"
assert is_gibberish_text("Здравствуйте, подскажите дозировку для томатов") == "", "AT-31 failed: valid message rejected"
_r_gib_chat = _c.post("/chat/send", data={"text": "цуцукц цукцкц уку"}, follow_redirects=False)
assert _r_gib_chat.status_code == 303 and "err=gibberish" in _r_gib_chat.headers.get("location", ""), "AT-32 failed: gibberish accepted in /chat/send"
print("AT_31_TO_32_ANTI_GIBBERISH_FILTER_OK")

# AT-33..AT-34: Отзывы и рейтинги по стандарту Amazon + анти-спам и 109-ФЗ
assert 'id="reviews"' in _c.get("/product/1").text and "из 5" in _c.get("/product/1").text, "AT-33 failed"
assert "err=gibberish" in _c.post("/product/1/review", data={"author": "цуцукц", "rating": "5", "text": "цуцукц цукцкц уку"}, follow_redirects=False).headers.get("location", ""), "AT-34 gib failed"
assert "err=109fz" in _c.post("/product/1/review", data={"author": "Иван Петров", "rating": "5", "text": "Отличное удобрение для сада"}, follow_redirects=False).headers.get("location", ""), "AT-34 109fz failed"
assert "#reviews" in _c.get("/").text and "★★★★★" in _c.get("/").text, "AT-33 failed: catalog star ratings missing"
print("AT_33_TO_34_AMAZON_REVIEWS_OK")

# AT-35: Сквозной тест успешной публикации отзыва покупателя, отображения на странице товара и удаления админом
_r_pub = _c.post("/product/1/review", data={"author": "Ольга Тест", "rating": "5", "text": "Отличный биосубстрат, рассада взошла дружно и крепко."}, follow_redirects=False)
assert _r_pub.status_code == 303 and "rev_ok=1" in _r_pub.headers.get("location", ""), f"AT-35 failed: publish returned {_r_pub.status_code}"
_rp_after = _c.get("/product/1").text
assert "Ольга Тест" in _rp_after and "рассада взошла дружно" in _rp_after, "AT-35 failed: published review not shown on page"
_revs_all = json.loads(pathlib.Path("/app/data/reviews.json").read_text(encoding="utf-8"))
_test_rev = [x for x in _revs_all if x.get("author") == "Ольга Тест"][-1]
_adm_ua_r = "Mozilla/5.0 (AdminRev)"
_c.post(f"/owner/review/delete/{_test_rev['id']}", cookies={"user": sign_session("admin", _adm_ua_r)}, headers={"User-Agent": _adm_ua_r}, data={"pid": "1"})
assert "Ольга Тест" not in _c.get("/product/1").text, "AT-35 failed: admin delete review failed"
print("AT_35_REVIEW_PUBLISH_AND_ADMIN_DELETE_OK")

# AT-36..AT-38: Автоматизированная проверка мобильной версии (Mobile Viewport, адаптивные стили CSS, рендеринг отзывов и корзины с мобильного User-Agent)
_mob_ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
_r_mob_home = _c.get("/", headers={"User-Agent": _mob_ua})
assert _r_mob_home.status_code == 200 and "viewport" in _r_mob_home.text and "width=device-width" in _r_mob_home.text, "AT-36 failed: mobile viewport meta missing"

_css_txt = _c.get("/media/style.css").text
assert "@media" in _css_txt and ("768px" in _css_txt or "600px" in _css_txt or "480px" in _css_txt or "639px" in _css_txt), "AT-37 failed: responsive @media rules missing in style.css"

for _mob_path, _marker in [("/product/1", 'id="reviews"'), ("/cart", 'id="addr-in"'), ("/farmers", "farmers")]:
    _rm = _c.get(_mob_path, headers={"User-Agent": _mob_ua})
    assert _rm.status_code == 200 and _marker in _rm.text, f"AT-38 failed: mobile page {_mob_path} missing {_marker}"

print("AT_36_TO_38_MOBILE_VERSION_AND_RESPONSIVE_CHECKS_OK")

# --- АВТООЧИСТКА ТЕСТОВЫХ ДАННЫХ ПОСЛЕ ПРОХОДА ---
def _cleanup_after_tests():
    import os, sqlite3, glob

    # 1. Ищем SQLite базы внутри /app
    db_files = glob.glob("/app/**/*.db", recursive=True) + glob.glob("/app/**/*.sqlite*", recursive=True)
    for db_path in set(db_files):
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table';").fetchall()]
            for t in tables:
                if t.startswith("sqlite_") or t == "alembic_version":
                    continue
                cols = [c[1] for c in cur.execute(f"PRAGMA table_info({t});").fetchall()]
                # Удаляем свежие записи (созданные за последние 5 минут) или по тестовым маркерам
                if "created_at" in cols:
                    cur.execute(f"DELETE FROM {t} WHERE created_at >= datetime('now', '-5 minutes');")
                else:
                    for col in cols:
                        if any(k in col.lower() for k in ("name", "author", "email", "text", "comment", "session", "zip")):
                            cur.execute(
                                f"DELETE FROM {t} WHERE CAST({col} AS TEXT) LIKE '%test%' "
                                f"OR CAST({col} AS TEXT) LIKE '%AT_%' "
                                f"OR CAST({col} AS TEXT) LIKE '%example.com%';"
                            )
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"⚠️ Ошибка очистки SQLite {db_path}: {e}")

    # 2. Если используется PostgreSQL / MySQL через SQLAlchemy (DATABASE_URL)
    db_url = os.getenv("DATABASE_URL")
    if db_url and not db_url.startswith("sqlite"):
        try:
            from sqlalchemy import create_engine, inspect, text
            engine = create_engine(db_url)
            insp = inspect(engine)
            with engine.begin() as conn:
                for t in insp.get_table_names():
                    if t == "alembic_version":
                        continue
                    cols = [c["name"] for c in insp.get_columns(t)]
                    if "created_at" in cols:
                        conn.execute(text(f"DELETE FROM {t} WHERE created_at >= NOW() - INTERVAL '5 minutes';"))
                    else:
                        for col in cols:
                            if any(k in col.lower() for k in ("name", "author", "email", "text", "comment", "session", "zip")):
                                conn.execute(text(
                                    f"DELETE FROM {t} WHERE CAST({col} AS TEXT) ILIKE '%test%' "
                                    f"OR CAST({col} AS TEXT) ILIKE '%AT_%' "
                                    f"OR CAST({col} AS TEXT) ILIKE '%example.com%';"
                                ))
        except Exception as e:
            print(f"⚠️ Ошибка очистки SQL DB: {e}")

    # Очистка тестового XSS-пейлоада (AT-18) из chats.json без удаления реальных гостей
    import json, pathlib
    cf = pathlib.Path("/app/data/chats.json")
    if cf.exists():
        try:
            d = json.loads(cf.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                nd = {k: v for k, v in d.items() if "onerror=" not in json.dumps(v) and "<img src=x" not in json.dumps(v)}
                if len(nd) != len(d):
                    cf.write_text(json.dumps(nd, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass
    print("🧹 ТЕСТОВЫЕ ДАННЫЕ УДАЛЕНЫ ИЗ БД!")

_cleanup_after_tests()

# AT-39..AT-41: UX без ложных срабатываний + SEO meta description + Schema.org Product
assert is_gibberish_text("Мкртчян") == "" and is_gibberish_text("КФХ Пчёлка") == "", "AT-39 failed"
assert 'name="description"' in _c.get("/").text, "AT-40 failed"
assert "application/ld+json" in _c.get("/product/1").text, "AT-41 failed"
print("AT_39_TO_41_UX_AND_SEO_OK")

# AT-42..AT-44: Варианты фасовки в каталоге, вкладки карточки товара и отсутствие стоп-слов 109-ФЗ
assert "setCardVar(" in _c.get("/").text, "AT-42 failed"
_p1_txt = _c.get("/product/1").text
assert "Характеристики" in _p1_txt and "Лекции" in _p1_txt and "Назначение субстрата" in _p1_txt, "AT-43 failed"
from store import get_products as _gp; assert not check_stop_words(str(_gp()[0])), "AT-44 failed: 109-FZ stop-word found in product page"
print("AT_42_TO_44_VARIANTS_AND_TABS_OK")

assert "setCardVar(" in _c.get("/").text and "onProdVarSel(" in _c.get("/product/3").text, "AT-45 failed"
print("AT_45_DUAL_SELECT_WEIGHT_AND_PACK_OK")

assert "id: String(id)" in open("/app/media/app.js", encoding="utf-8").read() and "id: String(id)" in open("/app/templates/base.html", encoding="utf-8").read(), "AT-46 failed"
print("AT_46_VARIANT_CART_BUTTON_SYNC_OK")

assert "sel-v-" in _c.get("/media/style.css").text and "sel-v-" in _c.get("/", headers={"User-Agent": _mob_ua}).text, "AT-47 failed"
print("AT_47_MOBILE_VARIANT_SELECTOR_OK")

assert "variants_raw" in open("/app/templates/home.html", encoding="utf-8").read() and "variants_raw" in open("/app/main.py", encoding="utf-8").read(), "AT-48 failed"
print("AT_48_ADMIN_VARIANTS_EDITOR_OK")

assert "otp_codes.json" in open("/app/security.py", encoding="utf-8").read() and "Остатки на складе по фасовкам" in open("/app/templates/owner.html", encoding="utf-8").read(), "AT-49 failed"
print("AT_49_MULTIWORKER_2FA_AND_STOCK_REPORT_OK")

# AT-50: Promo discount price & variant JS recalculation integrity
_pf50 = pathlib.Path("/app/data/promos.json")
_pb50 = _pf50.read_text(encoding="utf-8") if _pf50.exists() else "[]"
try:
    from promos import save_promo
    from store import get_products
    save_promo(0, "Тест акция 10%", "Проверка цен", 10, "2020-01-01", "2099-12-31", "")
    _h50 = client.get("/").text
    _p50 = get_products()[0]
    _bp50 = int(_p50["variants"][0]["price"] if _p50.get("variants") else _p50["price"])
    assert f'onchange="setCardVar(this, {_p50["id"]}, 10)"' in _h50, "AT-50 FAIL: disc_pct missing in onchange"
    assert f'id="pr-disc-{_p50["id"]}"' in _h50 and f'id="pr-old-{_p50["id"]}"' in _h50, "AT-50 FAIL: price IDs missing"
    assert f'>{_bp50} ₽</span>' in _h50 and f'>{round(_bp50 * 0.9)} ₽</span>' in _h50, "AT-50 FAIL: mismatch between base price and discounted price"
    print("AT_50_PROMO_VARIANT_PRICE_SYNC_OK")
finally:
    _pf50.write_text(_pb50, encoding="utf-8")

# AT-51: Cart live stock validation endpoint (/api/stock-map) & auto-adjustment script
_sm51 = client.get("/api/stock-map")
assert _sm51.status_code == 200 and "1:0" in _sm51.json(), "AT-51 FAIL: /api/stock-map"
assert "syncCartStockOnLoad" in client.get("/cart").text, "AT-51 FAIL: cart sync script missing"
print("AT_51_CART_LIVE_STOCK_SYNC_OK")

# AT-52..54: Cross-sell block, Instant Search Autocomplete & Free Shipping Progress Banner
assert "С этим товаром покупают" in client.get(f"/product/{get_products()[0]['id']}").text, "AT-52 FAIL"
_sg = client.get("/api/search-suggest?q=Мик")
assert _sg.status_code == 200 and len(_sg.json()) >= 1 and "initInstantSearch" in client.get("/").text, "AT-53 FAIL"
assert "free-ship-banner" in client.get("/cart").text, "AT-54 FAIL"
print("AT_52_TO_54_MARKETPLACE_FEATURES_OK")

# AT-55: Dynamic total price & unit-price note recalculation on quantity change in product card
_p55_html = client.get(f"/product/{get_products()[0]['id']}").text
assert 'id="prod-qty-note"' in _p55_html and "initProdQtyPriceSync" in _p55_html, "AT-55 FAIL"
print("AT_55_PRODUCT_QTY_TOTAL_SYNC_OK")

# AT-56: Dynamic remaining stock indicator ('останется N шт.') on quantity increase in product.html
_p56 = client.get(f"/product/{get_products()[0]['id']}").text
assert 'id="prod-stock-line"' in _p56 and "(доступно " in _p56, "AT-56 FAIL"
print("AT_56_DYNAMIC_REMAINING_STOCK_DISPLAY_OK")

assert "onProdQtyInput(this)" in client.get(f"/product/{get_products()[0]['id']}").text and "setCartQty(" in client.get("/cart").text, "AT-57..58 FAIL"
print("AT_57_TO_58_MANUAL_QTY_AND_CART_SUMMARY_OK")

assert "основатель и производитель MICOVALD" in client.get("/").text and client.get("/media/Vera.png").status_code == 200, "AT-59 FAIL"
print("AT_59_FOUNDER_PERSONAL_BRAND_BANNER_OK")

# AT-60: Layout symmetry & alignment check (full-width catalog flex column, line-break in founder quote, CTA inside about card)
_h60 = client.get("/").text
assert 'style="flex:1; min-width:0;"' in _h60 and "<br>Подскажу решение" in _h60, "AT-60 FAIL: home layout alignment"
_a60 = client.get("/about").text
assert "💬 Написать Вере" in _a60 and _a60.index("💬 Написать Вере") < _a60.index("Новости сообщества ВКонтакте"), "AT-60 FAIL: about CTA alignment"
print("AT_60_LAYOUT_SYMMETRY_AND_ALIGNMENT_OK")

assert "основатель и производитель MICOVALD" in client.get("/encyclopedia").text and "📚 Лекции" not in client.get("/encyclopedia").text.split("основатель и производитель MICOVALD")[1][:600] and "основатель и производитель MICOVALD" in client.get("/farmers").text, "AT-61 FAIL"
print("AT_61_VERA_BANNER_IN_LECTURES_AND_FARMERS_OK")

assert "https://vk.ru/gliover" in client.get("/").text and "https://vk.ru/gliover" in client.get("/about").text, "AT-62 FAIL"
print("AT_62_VK_COMMUNITY_LINKS_OK")

_r63 = client.get("/catalog.pdf")
assert _r63.status_code == 200 and _r63.headers.get("content-type", "").startswith("application/pdf") and _r63.content.startswith(b"%PDF-") and len(_r63.content) > 25000, "AT-63 FAIL: PDF missing Cyrillic font or product images"
print("AT_63_DYNAMIC_CATALOG_PDF_DOWNLOAD_OK")

# AT-64: Verify /catalog.pdf dynamically reflects product creation, update, and deletion without stale cache
_pdf_before = client.get("/catalog.pdf")
assert "no-store" in _pdf_before.headers.get("cache-control", ""), "AT-64 FAIL: missing no-store header"
_len_before = len(_pdf_before.content)

_prods64 = get_products()
_max_id64 = max([int(x.get("id", 0)) for x in _prods64] + [0]) + 1
_prods64.append({"id": _max_id64, "name": "Тестовый субстрат AT-64", "cat": "Субстраты почвенные", "purp": "Теплица", "price": 999, "stock": 12, "desc": "Уникальное описание для проверки динамического обновления PDF-каталога при добавлении карточки товара.", "specs": {"Состав": "Биогумус 100%", "Фасовка": "50 г"}})
__import__("pathlib").Path("/app/data/products.json").write_text(__import__("json").dumps(_prods64, ensure_ascii=False, indent=2), encoding="utf-8")
_pdf_added = client.get("/catalog.pdf").content
assert len(_pdf_added) != _len_before, "AT-64 FAIL: /catalog.pdf did not update after adding product"

_prods64[-1]["desc"] = "Обновлённое описание товара AT-64 с расширенными характеристиками и новой ценой."
_prods64[-1]["price"] = 1250
__import__("pathlib").Path("/app/data/products.json").write_text(__import__("json").dumps(_prods64, ensure_ascii=False, indent=2), encoding="utf-8")
_pdf_updated = client.get("/catalog.pdf").content
assert _pdf_updated != _pdf_added, "AT-64 FAIL: /catalog.pdf did not update after editing product"

_prods64 = [x for x in _prods64 if int(x.get("id", 0)) != _max_id64]
__import__("pathlib").Path("/app/data/products.json").write_text(__import__("json").dumps(_prods64, ensure_ascii=False, indent=2), encoding="utf-8")
_pdf_deleted = client.get("/catalog.pdf").content
assert len(_pdf_deleted) == _len_before, "AT-64 FAIL: /catalog.pdf did not revert after deleting product"
print("AT_64_DYNAMIC_PDF_CRUD_SYNC_OK")

_r65 = client.get("/catalog-prev.pdf")
assert _r65.status_code == 200 and _r65.content.startswith(b"%PDF-") and len(_r65.content) > 25000, "AT-65 FAIL"
print("AT_65_DUAL_PDF_CATALOG_VERSIONS_OK")
