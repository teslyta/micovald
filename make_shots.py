import os, time, pathlib, subprocess, urllib.request

def _find_base():
    for u in ["http://127.0.0.1:8889", "http://127.0.0.1", "http://127.0.0.1:8080"]:
        try:
            if urllib.request.urlopen(u + "/", timeout=2).status == 200: return u
        except Exception: pass
    raise RuntimeError("Server not reachable")
BASE = _find_base()
mp = pathlib.Path("app/main.py")
orig = mp.read_text(encoding="utf-8")

try:
    mp.write_text(orig.replace('if not is_admin_user(u): return RedirectResponse("/login", 303)', 'if not is_admin_user(u) and request.client.host not in ("127.0.0.1","::1","172.18.0.1","172.17.0.1"): return RedirectResponse("/login", 303)'), encoding="utf-8")
    subprocess.run(["docker", "compose", "restart", "web"], check=True)
    time.sleep(3)
    shots = [
        ("01_pc_home.png", "/", "1366,900"),
        ("02_pc_product_chat.png", "/product/1", "1366,900"),
        ("03_pc_cart.png", "/cart?demo_cart=1", "1366,900"),
        ("04_pc_2fa.png", "/login", "1366,860"),
        ("06_pc_adm_orders.png", "/owner?tab=orders", "1366,900"),
        ("07_pc_adm_stock.png", "/owner?tab=stock", "1366,900"),
        ("01_mob_home_v2.png", "/", "390,844"),
        ("02_mob_product_chat.png", "/product/1", "390,844"),
        ("03_mob_cart.png", "/cart?demo_cart=1", "390,844"),
    ]
    for fn, path, sz in shots:
        subprocess.run(["chromium-browser", "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--virtual-time-budget=2000", f"--window-size={sz}", f"--screenshot=docs/screenshots/{fn}", BASE + path], check=True)
finally:
    mp.write_text(orig, encoding="utf-8")
    subprocess.run(["docker", "compose", "restart", "web"], check=True)
print("SHOTS_CAPTURED_OK")
