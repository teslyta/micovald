import shutil, pathlib
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

W, H = 1240, 1754  # A4 150 DPI
today_str = datetime.now().strftime("%Y-%m-%d")
out = f"report/MICOVALD_Showcase_{today_str}.pdf"

try:
    f_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
    f_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
    f_sec = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 21)
except Exception:
    f_title = f_sub = f_sec = ImageFont.load_default()

def make_page(title, subtitle, blocks):
    pg = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(pg)
    d.rectangle([0, 0, W, 130], fill="#133829")
    d.text((48, 28), title, fill="#FFFFFF", font=f_title)
    d.text((48, 76), subtitle, fill="#C6DDD0", font=f_sub)
    for img_path, cap, y_top, max_h in blocks:
        d.text((48, y_top), cap, fill="#133829", font=f_sec)
        p = pathlib.Path(img_path)
        if p.exists():
            im = Image.open(p).convert("RGB")
            ratio = min((W - 96) / im.width, max_h / im.height)
            nw, nh = int(im.width * ratio), int(im.height * ratio)
            im = im.resize((nw, nh), Image.Resampling.LANCZOS)
            pg.paste(im, (48, y_top + 36))
    return pg

p1 = make_page(
    "MICOVALD (v1.2 FINAL) — Презентация платформы и QA-аудит",
    f"Автор и архитектор: Сивкова Ольга | AI-соавтор: Google AI (Gemini) | {today_str}",
    [("docs/screenshots/01_pc_home.png", "Главная витрина (ПК): личный бренд основателя Веры, фасовки и каталог (85 проверок, 98.6%)", 160, 1460)]
)
p2 = make_page(
    "Экранные формы: Карточка товара и Корзина (ПК)",
    "Ручной ввод количества с проверкой склада, зачёркнутые цены и сводка под товарами",
    [
        ("docs/screenshots/02_pc_product_chat.png", "Карточка товара: фасовки, ручной ввод количества и живой остаток", 155, 700),
        ("docs/screenshots/03_pc_cart.png", "Корзина: ручной ввод количества, зачёркнутые цены и расчёт сразу под товарами", 915, 720),
    ]
)
p3 = make_page(
    "Кабинет владельца (/owner): Складской отчёт по фасовкам и КУДиР ФНС",
    "Упаковки, вес 1 упаковки, общий вес (г/кг) + CSV-экспорт и учёт заказов",
    [
        ("docs/screenshots/07_pc_adm_stock.png", "Остатки на складе по фасовкам и общему весу (/owner?tab=stock)", 155, 700),
        ("docs/screenshots/06_pc_adm_orders.png", "Заказы, трек-номера Почты РФ/СДЭК и книга учёта КУДиР ФНС", 915, 720),
    ]
)

p4 = Image.new("RGB", (W, H), "#FFFFFF")
d4 = ImageDraw.Draw(p4)
d4.rectangle([0, 0, W, 130], fill="#133829")
d4.text((48, 28), "Адаптивная мобильная версия (Смартфон 390×844)", fill="#FFFFFF", font=f_title)
d4.text((48, 76), "Главная витрина, карточка товара и корзина на экране смартфона", fill="#C6DDD0", font=f_sub)
for idx, (pth, cap) in enumerate([("docs/screenshots/01_mob_home_v2.png", "Главная (Mobile)"), ("docs/screenshots/02_mob_product_chat.png", "Товар (Mobile)"), ("docs/screenshots/03_mob_cart.png", "Корзина (Mobile)")]):
    xp = 48 + idx * 390
    d4.text((xp, 165), cap, fill="#133829", font=f_sec)
    if pathlib.Path(pth).exists():
        im = Image.open(pth).convert("RGB")
        ratio = min(350 / im.width, 1380 / im.height)
        im = im.resize((int(im.width * ratio), int(im.height * ratio)), Image.Resampling.LANCZOS)
        p4.paste(im, (xp, 205))
d4.text((48, H - 55), "Copyright © 2026 Сивкова Ольга. Репозиторий: https://github.com", fill="#4B5563", font=f_sub)

p1.save(out, "PDF", resolution=150.0, save_all=True, append_images=[p2, p3, p4])
shutil.copyfile(out, "report/MICOVALD_Showcase.pdf")

rp = pathlib.Path("README.md")
rt = rp.read_text(encoding="utf-8")
if "07_pc_adm_stock.png" not in rt:
    rt = rt.replace("06_pc_adm_orders.png)", "06_pc_adm_orders.png)\n\n### Складской отчёт по фасовкам и общему весу (`/owner?tab=stock`)\n![Складской отчёт ПК](https://github.com)")
    rp.write_text(rt, encoding="utf-8")
print("PDF_AND_README_UPDATED_OK:", out)
