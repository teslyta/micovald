import shutil, pathlib, textwrap
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

W, H = 1240, 1754
today_str = datetime.now().strftime("%Y-%m-%d")
out = f"report/MICOVALD_Showcase_{today_str}.pdf"

try:
    f_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
    f_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    f_sec = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)
    f_txt = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    f_bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
except Exception:
    f_title = f_sub = f_sec = f_txt = f_bold = ImageFont.load_default()

def draw_summary_box(d, y_top, heading, bullets):
    lines = []
    for b in bullets:
        lines.extend(textwrap.wrap("• " + b, width=116))
    box_h = 44 + len(lines) * 22 + 12
    d.rounded_rectangle([48, y_top, W - 48, y_top + box_h], radius=12, fill="#F3F8F5", outline="#C6DDD0", width=2)
    d.text((66, y_top + 12), heading, fill="#133829", font=f_bold)
    cy = y_top + 40
    for ln in lines:
        d.text((66, cy), ln, fill="#1F2937", font=f_txt)
        cy += 22
    return y_top + box_h + 16

def make_single_page(title, subtitle, summary_title, summary_bullets, img_path, img_caption):
    pg = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(pg)
    d.rectangle([0, 0, W, 122], fill="#133829")
    d.text((48, 24), title, fill="#FFFFFF", font=f_title)
    d.text((48, 70), subtitle, fill="#C6DDD0", font=f_sub)

    y_after_box = draw_summary_box(d, 140, summary_title, summary_bullets)
    d.text((48, y_after_box), img_caption, fill="#133829", font=f_sec)
    y_img = y_after_box + 32
    max_h = H - y_img - 56

    p = pathlib.Path(img_path)
    if p.exists():
        im = Image.open(p).convert("RGB")
        ratio = min((W - 96) / im.width, max_h / im.height)
        nw, nh = int(im.width * ratio), int(im.height * ratio)
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
        x_centered = (W - nw) // 2
        pg.paste(im, (x_centered, y_img))

    d.text((48, H - 38), f"MICOVALD v1.2 • Автор и архитектор: Сивкова Ольга • Сообщество ВК: https://vk.ru/gliover • {today_str}", fill="#6B7280", font=f_txt)
    return pg

p1 = make_single_page(
    "1. Главная витрина и личный бренд производителя (ПК)",
    "Платформа MICOVALD (v1.2 FINAL) • 90 автотестов и проверок безопасности (~98.8% покрытия)",
    "Краткая справка и итоги по витрине:",
    [
        "Представлен личный бренд основателя и производителя Веры (г. Санкт-Петербург) с прямым переходом в живой чат и лекции.",
        "Реализованы мультифасовки (10–200 г), синхронизация бейджей в шапке (Избранное, Корзина, Чат) и счётчика [− 3 +] в каталоге.",
        "Все тексты соответствуют 109-ФЗ (проверка орфографии и запрещённых терминов автоматизирована в тестах AT-28..29)."
    ],
    "docs/screenshots/01_pc_home.png",
    "Главная страница магазина (1366×900, полный масштаб):"
)

p2 = make_single_page(
    "2. Карточка товара и динамическая корзина с авторасчётом",
    "Выбор фасовок, ручной ввод количества с проверкой склада и зачёркнутые цены по акциям",
    "Краткая справка по сценарию покупки:",
    [
        "В карточке товара и в корзине доступен ручной ввод количества с клавиатуры с мгновенной проверкой доступного остатка.",
        "При активной акции отображается старая зачёркнутая цена и итоговая экономия, а блок «Итого к оплате» закреплён прямо под товарами.",
        "Поддерживается расчёт доставки Почтой России, автоподстановка индекса/города и проверка индекса (6 цифр для РФ)."
    ],
    "docs/screenshots/03_pc_cart.png",
    "Корзина покупателя с ручным вводом количества и расчётом под товарами:"
)

p3 = make_single_page(
    "3. Раздел «Для фермеров» (/farmers) и динамический PDF-каталог",
    "B2B-заявки для хозяйств и актуальный / архивный PDF-прайс-лист без кэширования",
    "Краткая справка по B2B-инструментам и PDF-каталогам:",
    [
        "На странице /farmers размещены форма оптового запроса, плашка основателя Веры и кнопки скачивания двух версий PDF-каталога.",
        "Новый каталог (/catalog.pdf) обновляется мгновенно при любом добавлении, изменении или удалении товара (Cache-Control: no-store).",
        "Архивный каталог прошлого месяца (/catalog-prev.pdf) фиксируется одной кнопкой из кабинета владельца для сравнения цен."
    ],
    "docs/screenshots/08_pc_farmers.png",
    "Раздел для фермеров и оптовых заказчиков (/farmers):"
)

p4 = make_single_page(
    "4. Динамический PDF-каталог и прайс-лист (/catalog.pdf)",
    "Автоматическая вёрстка с фото упаковок, всеми фасовками, описанием и характеристиками",
    "Состав сгенерированного прайс-листа MICOVALD_Catalog_Actual.pdf:",
    [
        "Каждая карточка содержит актуальное фото упаковки, категорию, назначение, все фасовки, цены и точные остатки на складе.",
        "Выводится полное описание без обрезания, блок характеристик и прямая ссылка на сообщество ВКонтакте: https://vk.ru/gliover.",
        "Открывается в новой вкладке браузера (inline) и доступен для мгновенной печати или пересылки снабженцам."
    ],
    "docs/screenshots/09_pc_catalog_pdf.png",
    "Сгенерированный фирменный PDF-каталог продукции:"
)

p5 = make_single_page(
    "5. Кабинет владельца: Складской отчёт по фасовкам и весу",
    "Детализированный учёт остатков в упаковках, граммах и килограммах + CSV-экспорт",
    "Краткая справка по складскому учёту:",
    [
        "Вкладка «Остатки на складе» рассчитывает остатки по каждой фасовке в штуках, вес 1 упаковки и суммарный вес по позиции и по всему складу.",
        "Доступна выгрузка CSV для Excel/1С и кнопка «Зафиксировать текущий каталог как прошлый месяц» перед обновлением цен.",
        "Доступ в кабинет защищён паролем, капчей, 2FA (Email/SMS) и привязкой сессии к IP и User-Agent."
    ],
    "docs/screenshots/07_pc_adm_stock.png",
    "Складской отчёт по фасовкам и общему весу:"
)

p6 = make_single_page(
    "6. Кабинет владельца: Управление заказами и КУДиР ФНС",
    "Статусы заказов, трек-номера Почты России/СДЭК и книга учёта доходов и расходов",
    "Краткая справка по заказам и налоговому учёту:",
    [
        "Вкладка «Заказы и КУДиР» объединяет обработку заказов, ввод трек-номеров доставки и автоматический журнал операций КУДиР.",
        "Поддерживается ручное добавление приходов/расходов и выгрузка книги учёта доходов и расходов (КУДиР) в CSV для ФНС.",
        "Все действия администратора и изменения цен фиксируются в защищённом журнале аудита."
    ],
    "docs/screenshots/06_pc_adm_orders.png",
    "Управление заказами и книга учёта доходов и расходов КУДиР:"
)

def make_mobile_pair_page(title, subtitle, summary_title, summary_bullets, left_item, right_item):
    pg = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(pg)
    d.rectangle([0, 0, W, 122], fill="#133829")
    d.text((48, 24), title, fill="#FFFFFF", font=f_title)
    d.text((48, 70), subtitle, fill="#C6DDD0", font=f_sub)
    y_mob = draw_summary_box(d, 140, summary_title, summary_bullets)
    for idx, (pth, cap) in enumerate([left_item, right_item]):
        xp = 68 + idx * 570
        d.text((xp, y_mob + 4), cap, fill="#133829", font=f_sec)
        p = pathlib.Path(pth)
        if p.exists():
            im = Image.open(p).convert("RGB")
            ratio = min(520 / im.width, (H - y_mob - 92) / im.height)
            im = im.resize((int(im.width * ratio), int(im.height * ratio)), Image.Resampling.LANCZOS)
            pg.paste(im, (xp, y_mob + 36))
    d.text((48, H - 38), f"MICOVALD v1.2 • Автор и архитектор: Сивкова Ольга • Сообщество ВК: https://vk.ru/gliover • {today_str}", fill="#6B7280", font=f_txt)
    return pg

p7 = make_mobile_pair_page(
    "7. Мобильная версия: Главная витрина и Карточка товара",
    "Адаптивный интерфейс для смартфонов (390×920, полный экран с подвалом)",
    "Краткая справка по мобильной витрине и карточке товара:",
    [
        "Шапка, поиск, меню, портрет основателя Веры, 2-колоночный каталог и подвал корректно отображаются на экранах от 360 px.",
        "В карточке товара на смартфоне доступны выбор фасовок, ручной ввод количества, 4 информационные вкладки и подвал сайта."
    ],
    ("docs/screenshots/01_mob_home_v2.png", "Главная витрина (Смартфон, с подвалом)"),
    ("docs/screenshots/02_mob_product_chat.png", "Карточка товара (Смартфон, с подвалом)")
)

p8 = make_mobile_pair_page(
    "8. Мобильная версия: Корзина и Раздел «Для фермеров»",
    "Оформление заказа, B2B-заявка и скачивание PDF-каталогов со смартфона",
    "Итоги QA-аудита мобильной версии и готовности к продакшену:",
    [
        "В мобильной корзине доступны ручной ввод количества, расчёт стоимости и доставка Почтой России с автоподстановкой города.",
        "На странице «Для фермеров» со смартфона доступны оптовая заявка и открытие обоих PDF-каталогов; пройдено 90 автотестов (~98.8%)."
    ],
    ("docs/screenshots/03_mob_cart.png", "Корзина покупателя (Смартфон, с подвалом)"),
    ("docs/screenshots/04_mob_farmers.png", "Раздел «Для фермеров» (Смартфон, с подвалом)")
)

p1.save(out, "PDF", resolution=150.0, save_all=True, append_images=[p2, p3, p4, p5, p6, p7, p8])
shutil.copyfile(out, "report/MICOVALD_Showcase.pdf")
print("8_PAGE_PDF_WITH_FULL_MOBILE_AND_CLEAN_TITLES_OK:", out)
