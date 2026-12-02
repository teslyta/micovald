import shutil, pathlib
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors

pdfmetrics.registerFont(TTFont("DejaVu", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DejaVuBold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
W, H = A4
today_str = datetime.now().strftime("%Y-%m-%d")
out = f"report/MICOVALD_Showcase_{today_str}.pdf"
c = canvas.Canvas(out, pagesize=A4)

def hdr(t, s):
    c.setFillColor(colors.HexColor("#133829")); c.rect(0, H - 70, W, 70, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("DejaVuBold", 14.5); c.drawString(36, H - 30, t)
    c.setFont("DejaVu", 9.5); c.setFillColor(colors.HexColor("#C6DDD0")); c.drawString(36, H - 50, s)

hdr("MICOVALD (v1.2 FINAL) — Презентация платформы и QA-аудит", f"Автор и архитектор: Сивкова Ольга | AI-соавтор: Google AI (Gemini) | {today_str}")
c.setFillColor(colors.HexColor("#133829")); c.setFont("DejaVuBold", 11); c.drawString(36, H - 95, "Главная витрина (ПК): личный бренд основателя Веры, фасовки и каталог (85 проверок, 98.6%)")
c.drawImage("docs/screenshots/01_pc_home.png", 36, 52, width=W - 72, height=660, preserveAspectRatio=True, anchor="n"); c.showPage()

hdr("Экранные формы: Карточка товара и Корзина (ПК)", "Ручной ввод количества с проверкой склада, зачёркнутые цены и сводка под товарами")
c.setFillColor(colors.HexColor("#133829")); c.setFont("DejaVuBold", 10.5); c.drawString(36, H - 94, "Карточка товара: фасовки, ручной ввод количества и живой остаток")
c.drawImage("docs/screenshots/02_pc_product_chat.png", 36, H - 410, width=W - 72, height=305, preserveAspectRatio=True, anchor="n")
c.drawString(36, H - 430, "Корзина: ручной ввод количества, зачёркнутые цены и расчёт сразу под товарами")
c.drawImage("docs/screenshots/03_pc_cart.png", 36, 48, width=W - 72, height=325, preserveAspectRatio=True, anchor="n"); c.showPage()

hdr("Кабинет владельца (/owner): Складской отчёт по фасовкам и КУДиР ФНС", "Упаковки, вес 1 упаковки, общий вес (г/кг) + CSV-экспорт и учёт заказов")
c.setFillColor(colors.HexColor("#133829")); c.setFont("DejaVuBold", 10.5); c.drawString(36, H - 94, "Остатки на складе по фасовкам и общему весу (/owner?tab=stock)")
c.drawImage("docs/screenshots/07_pc_adm_stock.png", 36, H - 410, width=W - 72, height=305, preserveAspectRatio=True, anchor="n")
c.drawString(36, H - 430, "Заказы, трек-номера Почты РФ/СДЭК и книга учёта КУДиР ФНС")
c.drawImage("docs/screenshots/06_pc_adm_orders.png", 36, 48, width=W - 72, height=325, preserveAspectRatio=True, anchor="n"); c.showPage()

hdr("Адаптивная мобильная версия (Смартфон 390×844)", "Главная витрина, карточка товара и корзина на экране смартфона")
for pth, cap, xp in [("docs/screenshots/01_mob_home_v2.png", "Главная (Mobile)", 36), ("docs/screenshots/02_mob_product_chat.png", "Товар (Mobile)", 214), ("docs/screenshots/03_mob_cart.png", "Корзина (Mobile)", 392)]:
    c.setFillColor(colors.HexColor("#133829")); c.setFont("DejaVuBold", 9); c.drawString(xp, H - 98, cap)
    c.drawImage(pth, xp, 160, width=165, height=540, preserveAspectRatio=True, anchor="n")
c.save()
shutil.copyfile(out, "report/MICOVALD_Showcase.pdf")

rp = pathlib.Path("README.md")
rt = rp.read_text(encoding="utf-8")
if "07_pc_adm_stock.png" not in rt:
    rt = rt.replace("06_pc_adm_orders.png)", "06_pc_adm_orders.png)\n\n### Складской отчёт по фасовкам и общему весу (`/owner?tab=stock`)\n![Складской отчёт ПК](https://github.com)")
    rp.write_text(rt, encoding="utf-8")
print("PDF_AND_README_UPDATED:", out)
