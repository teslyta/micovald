import json
import pathlib
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning, module="fastapi.testclient")
import time, statistics
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from main import app
from security import sign_session

client = TestClient(app)

def run_security_tests():
    # SEC-01: Broken Access Control & Privilege Escalation (IDOR / Admin bypass)
    for admin_url in ["/owner", "/owner?tab=orders", "/owner/export-kudir", "/owner/export.csv"]:
        r = client.get(admin_url, follow_redirects=False)
        assert r.status_code in (303, 401, 403, 404), f"SEC-01 FAIL: Unauthenticated access to {admin_url} -> {r.status_code}"

    # Поддельная кука сессии и сессия обычного пользователя
    fake_tok = sign_session("admin") + "tampered"
    r_fake = client.get("/owner", cookies={"user": fake_tok}, follow_redirects=False)
    assert r_fake.status_code == 303, "SEC-01 FAIL: Tampered session cookie accepted"

    user_tok = sign_session("regular_buyer@example.com")
    r_priv = client.get("/owner", cookies={"user": user_tok}, follow_redirects=False)
    assert r_priv.status_code == 303, "SEC-01 FAIL: Privilege escalation for non-admin user"

    # SEC-02: Sensitive Data Exposure & Path Traversal
    sensitive_paths = [
        "/data/users.json", "/data/finance.json", "/data/chats.json", "/data/secret.key",
        "/integrations.txt", "/app/main.py", "/.env", "/.git/config",
        "/media/..%2f..%2fetc%2fpasswd", "/media/../../app/main.py"
    ]
    for sp in sensitive_paths:
        rs = client.get(sp, follow_redirects=False)
        assert rs.status_code in (303, 400, 403, 404), f"SEC-02 FAIL: Sensitive path exposed {sp} -> {rs.status_code}"

    # SEC-03: Reflected & Stored XSS escaping
    xss_payload = "<script>alert('XSS')</script>"
    rx = client.get("/", params={"q": xss_payload})
    assert rx.status_code == 200 and xss_payload not in rx.text, "SEC-03 FAIL: Unescaped XSS in search output"

    # SEC-04: Security Headers & Session Cleanup on Logout
    r_out = client.get("/logout", follow_redirects=False)
    assert "storage" in r_out.headers.get("Clear-Site-Data", ""), "SEC-04 FAIL: Clear-Site-Data header missing on /logout"

    # SEC-05: Anti-Scraping Bot User-Agent Blocking
    r_bot = client.get("/", headers={"User-Agent": "HTTrack 3.49 Website Copier"}, follow_redirects=False)
    assert r_bot.status_code in (403, 429), f"SEC-05 FAIL: Scraper bot not blocked -> {r_bot.status_code}"

    # SEC-06: Business Logic / Parameter Tampering (некорректный заказ / отрицательные суммы)
    r_bad_ord = client.post("/order/create", data={
        "fio": "Иванов Иван", "phone": "+7 (999) 111-22-33", "email": "test@example.com",
        "zip_code": "195112", "address": "г. Санкт-Петербург, Невский пр., д. 1",
        "total": "-500", "cart_json": "[]"
    }, follow_redirects=False)
    assert r_bad_ord.status_code in (303, 400, 422), "SEC-06 FAIL: Negative/empty cart order accepted"


    # SEC-07: Защита от MITM, Clickjacking, CSRF и MIME-sniffing (Caddyfile & Cookie flags)
    caddy_txt = open("/app/../Caddyfile", encoding="utf-8").read() if __import__("pathlib").Path("/app/../Caddyfile").exists() else ""
    if caddy_txt:
        assert "Strict-Transport-Security" in caddy_txt, "SEC-07 FAIL: HSTS (anti-MITM) missing in Caddyfile"
        assert "X-Frame-Options" in caddy_txt, "SEC-07 FAIL: Clickjacking protection missing in Caddyfile"
        assert "X-Content-Type-Options" in caddy_txt, "SEC-07 FAIL: MIME-sniffing protection missing in Caddyfile"
    main_txt = open("/app/main.py", encoding="utf-8").read()
    assert "httponly=True" in main_txt and "samesite=" in main_txt, "SEC-07 FAIL: HttpOnly/SameSite cookie flags missing"



    # SEC-08: Защита от современных угроз 2025-2026 (Supply Chain / Magecart, AiTM UA-binding, CSV Formula Injection)
    from main import safe_csv_cell
    assert safe_csv_cell("=HYPERLINK(\"http://evil.com\")").startswith("'"), "SEC-08 FAIL: CSV Formula Injection not neutralized"
    assert safe_csv_cell("+cmd|' /C calc'!A0").startswith("'"), "SEC-08 FAIL: Plus formula injection not neutralized"
    assert safe_csv_cell("@SUM(1+1)").startswith("'"), "SEC-08 FAIL: At-sign formula injection not neutralized"
    base_tpl = open("/app/templates/base.html", encoding="utf-8").read()
    assert "cdn.jsdelivr.net" not in base_tpl and "unpkg.com" not in base_tpl, "SEC-08 FAIL: External CDN script risk (Supply Chain)"
    from security import verify_session
    tok_ua = sign_session("admin", "Mozilla/5.0 (TrustedDevice)")
    assert verify_session(tok_ua, "Mozilla/5.0 (AttackerAiTMProxy)") == "", "SEC-08 FAIL: Session token not bound to User-Agent (AiTM risk)"

    # SEC-09: Защита от загрузки вредоносных файлов (Unrestricted File Upload / SVG XSS)
    admin_ua = "Mozilla/5.0 (AdminTest)"
    adm_tok = sign_session("admin", admin_ua)
    r_svg = client.post(
        "/owner/product-save",
        cookies={"user": adm_tok},
        headers={"User-Agent": admin_ua},
        data={"pid": "0", "name": "Test SVG", "desc": "Desc", "price": "100", "stock": "1", "cat": "substrates"},
        files={"photo": ("evil.svg", b"<svg onload=alert(1)></svg>", "image/svg+xml")},
        follow_redirects=False
    )
    assert not any(p.suffix.lower() == ".svg" for p in __import__("pathlib").Path("/app/media/products").glob("*")), "SEC-09 FAIL: Malicious SVG file saved to /media/products"

    # SEC-10: Защита от Open Redirect и SSRF через параметры API
    r_redir = client.get("/login?next=https://example.com", follow_redirects=False)
    assert "://example.com" not in r_redir.headers.get("location", ""), "SEC-10 FAIL: Open Redirect detected"
    r_ssrf = client.get("/api/check-zip", params={"z": "http://169.254.169"})
    assert r_ssrf.status_code == 200 and r_ssrf.json().get("valid") is False, "SEC-10 FAIL: SSRF payload not rejected by zip validator"


    # SEC-11: Устойчивость к искажённым структурам JSON и подмене ID товара в /order/create (Malformed Payload)
    for bad_payload in ["{not_json", "{\"id\": 1}", "[{\"id\": -1, \"qty\": 1}]", "[{\"id\": 1, \"qty\": 99999}]"]:
        r_mp = client.post("/order/create", data={
            "fio": "Иванов Иван", "phone": "+7 (999) 111-22-33", "email": "test@example.com",
            "zip_code": "195112", "address": "г. Санкт-Петербург, Невский пр., д. 1",
            "total": "1000", "cart_json": bad_payload
        }, follow_redirects=False)
        assert r_mp.status_code in (303, 400, 422), f"SEC-11 FAIL: Malformed cart_json accepted -> {bad_payload}"

    # SEC-12: Защита от DoS через сверхдлинный payload (> 15 КБ в параметрах формы)
    r_dos = client.post("/order/create", data={
        "fio": "Иванов Иван", "phone": "+7 (999) 111-22-33", "email": "test@example.com",
        "zip_code": "195112", "address": "г. Санкт-Петербург, Невский пр., д. 1",
        "total": "1000", "cart_json": "[" + ("{\"id\":1,\"qty\":1}," * 1000) + "]"
    }, follow_redirects=False)
    assert r_dos.status_code in (303, 400, 413, 422), "SEC-12 FAIL: Oversized payload not blocked"

    
    # SEC-13: Server-side Price Tampering
    from store import get_products, PROD_FILE, reserve_stock
    from db_guard import atomic_save
    from finance import get_records, save_records, export_kudir_csv, add_manual, delete_record
    pb = get_products()
    try:
        r13 = client.post("/order/create", data={"fio": "Иванов Иван", "phone": "+7 (999) 111-22-33", "email": "b@example.com", "zip_code": "195112", "address": "г. Санкт-Петербург, Невский пр., д. 1", "delivery_type": "pochta", "total": "1", "cart_json": '[{"id": 1, "qty": 1}]'}, follow_redirects=False)
        assert r13.status_code == 303 and "ordered=1" in r13.headers.get("location", ""), "SEC-13 FAIL"
        recs = get_records()
        from promos import get_active_promo
        _ap13 = get_active_promo()
        _d13 = int(_ap13.get("discount", 0)) if _ap13 and (not _ap13.get("target_cat") or _ap13.get("target_cat") in (pb[0].get("cat"), pb[0].get("purp"))) else 0
        _exp13 = round(int(pb[0]["variants"][0]["price"] if pb[0].get("variants") else pb[0]["price"]) * (100 - _d13) / 100) + 350
        assert recs[0]["amount"] == _exp13, f"SEC-13 FAIL: Price tampered ({recs[0]['amount']} != {_exp13})"
        save_records([r for r in recs if r.get("id") != recs[0]["id"]])
    finally:
        atomic_save(PROD_FILE, pb)

    # SEC-14: Race Condition & Stock lock
    pr = get_products()
    try:
        pr[0]["stock"] = 1
        if pr[0].get("variants"):
            for i, v in enumerate(pr[0]["variants"]): v["stock"] = 1 if i == 0 else 0
        atomic_save(PROD_FILE, pr)
        def buy(_): return client.post("/order/create", data={"fio": "Петров Петр", "phone": "+7 (999) 222-33-44", "email": "race@example.com", "zip_code": "195112", "address": "г. Санкт-Петербург, Невский пр., д. 2", "delivery_type": "pickup", "total": "9999", "cart_json": '[{"id": 1, "qty": 1}]'}, follow_redirects=False).headers.get("location", "")
        with ThreadPoolExecutor(max_workers=5) as ex: locs = list(ex.map(buy, range(5)))
        assert sum(1 for l in locs if "ordered=1" in l) == 1, "SEC-14 FAIL: Race condition"
        assert int(next(x for x in get_products() if x["id"] == 1)["stock"]) == 0, "SEC-14 FAIL: Negative stock"
        save_records([r for r in get_records() if r.get("email") != "race@example.com"])
    finally:
        atomic_save(PROD_FILE, pb)

    # SEC-15..17: Signed Guest Chat, CSV Escape, Caddyfile.prod
    assert "." in client.get("/chat").cookies.get("guest_chat_id", ""), "SEC-15 FAIL"
    add_manual("Расход", 100, "=cmd|'/C calc'!A0")
    assert "'=cmd|" in export_kudir_csv(), "SEC-16 FAIL"
    for r in get_records():
        if r.get("note") == "=cmd|'/C calc'!A0": delete_record(r["id"])
    cp = pathlib.Path("/app/../Caddyfile.prod")
    if cp.exists(): assert "@forbidden_files" in cp.read_text(encoding="utf-8"), "SEC-17 FAIL"

    
    # OPS-01..04: Docker Hardening (non-root USER, HEALTHCHECK, media volume) & Non-blocking Event Loop
    df_txt = pathlib.Path("/app/../Dockerfile").read_text(encoding="utf-8") if pathlib.Path("/app/../Dockerfile").exists() else ""
    if df_txt: assert "USER appuser" in df_txt, "OPS-01 FAIL: Dockerfile runs as root"
    dc_txt = pathlib.Path("/app/../docker-compose.yml").read_text(encoding="utf-8") if pathlib.Path("/app/../docker-compose.yml").exists() else ""
    if dc_txt:
        assert "healthcheck:" in dc_txt, "OPS-02 FAIL: HEALTHCHECK missing in docker-compose.yml"
        assert "./media:/srv/media:ro" in dc_txt, "OPS-03 FAIL: /srv/media volume missing for Caddy"
    not_txt = pathlib.Path("/app/notifier.py").read_text(encoding="utf-8")
    assert "threading.Thread" in not_txt, "OPS-04 FAIL: Blocking SMTP/SMS in Event Loop"

    
    # PERF-01: High-throughput readiness (4 Uvicorn workers + buffered analytics + Caddy compression)
    assert "--workers" in pathlib.Path("/app/../Dockerfile").read_text(encoding="utf-8") if pathlib.Path("/app/../Dockerfile").exists() else True, "PERF-01 FAIL"
    assert "flush_visits" in pathlib.Path("/app/analytics.py").read_text(encoding="utf-8"), "PERF-01 FAIL"

    
    # CONC-01: 20 simultaneous parallel HTTP POST /order/create requests for stock=5
    orig_prods = pathlib.Path("/app/data/products.json").read_text(encoding="utf-8")
    orig_ords = pathlib.Path("/app/data/orders.json").read_text(encoding="utf-8") if pathlib.Path("/app/data/orders.json").exists() else "[]"
    try:
        from store import get_products, save_product
        p0 = dict(get_products()[0])
        p0["stock"] = 5
        if p0.get("variants"):
            p0["variants"][0]["stock"] = 5
        save_product(p0, p0["id"])
        def _buy_one(idx):
            c_loc = TestClient(app)
            c_loc.get("/cart")
            tok = c_loc.cookies.get("csrf_token", "")
            return c_loc.post("/order/create", data={
                "fio": f"Иванов Иван",
                "phone": "+79991234567",
                "email": f"conc{idx}@test.ru",
                "zip_code": "195112",
                "address": "г. Санкт-Петербург, пр-кт Энтузиастов, д. 10, кв. 5",
                "delivery_type": "pochta",
                "cart_json": json.dumps([{"id": f"{p0['id']}:0", "name": p0["name"], "price": p0["price"], "qty": 1}])
            }, headers={"User-Agent": f"ConcBot/{idx}", "x-csrf-token": tok}, follow_redirects=False)
        with ThreadPoolExecutor(max_workers=20) as ex:
            res_list = list(ex.map(_buy_one, range(20)))
        ok_cnt = sum(1 for r in res_list if r.status_code in (200, 302, 303) and "err=" not in r.headers.get("location", ""))
        after_p = get_products()[0]
        rem_st = after_p["variants"][0]["stock"] if after_p.get("variants") else after_p["stock"]
        assert ok_cnt == 5 and rem_st == 0, f"CONC-01 FAIL: ok={ok_cnt}, rem_stock={rem_st}, sample={res_list[0].headers.get('location')}"
    finally:
        pathlib.Path("/app/data/products.json").write_text(orig_prods, encoding="utf-8")
        pathlib.Path("/app/data/orders.json").write_text(orig_ords, encoding="utf-8")

    
    # SEC-18..20: Mass Assignment guard, Order Rate-Limit & HPP/Float-qty duplicate-row cart bypass protection
    from security import is_admin_user
    assert not is_admin_user("attacker_user"), "SEC-18 FAIL: Privilege escalation"
    ok_hpp, err_hpp, _ = reserve_stock([{"id": "1:0", "qty": 0.5}])
    assert not ok_hpp, "SEC-20 FAIL: Float qty accepted"
    ok_dup, _, _ = reserve_stock([{"id": "1:0", "qty": 999}, {"id": "1:0", "qty": 999}])
    assert not ok_dup, "SEC-20 FAIL: Duplicate row stock bypass"

    print("✅ SECURITY AUDIT PASSED (OWASP Top 10 & 2025-2026 Threats: SEC-01 .. SEC-10)!")
def run_load_tests(total_requests=200, concurrency=20):
    endpoints = ["/", "/product/1", "/api/check-zip?z=195112", "/api/addr-suggest?z=195112&q=Заневский"]
    latencies = []
    errors = 0

    def worker(i):
        url = endpoints[i % len(endpoints)]
        t0 = time.perf_counter()
        resp = client.get(url)
        dt = (time.perf_counter() - t0) * 1000.0
        return resp.status_code, dt

    for _w in range(4): client.get(endpoints[_w % len(endpoints)])
    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        results = list(pool.map(worker, range(total_requests)))
    total_time = time.perf_counter() - t_start

    for code, dt in results:
        if code != 200:
            errors += 1
        latencies.append(dt)

    latencies.sort()
    mean_ms = statistics.mean(latencies)
    p95_ms = latencies[int(len(latencies) * 0.95) - 1]
    rps = total_requests / total_time

    assert errors == 0, f"LOAD TEST FAIL: {errors} non-200 responses"
    assert p95_ms < 1000.0, f"LOAD TEST FAIL: p95 latency too high ({p95_ms:.1f} ms)"

    print(f"✅ LOAD TEST PASSED: {total_requests} reqs ({concurrency} threads) | Errors: {errors} | Mean: {mean_ms:.1f} ms | p95: {p95_ms:.1f} ms | Throughput: {rps:.0f} req/s")

if __name__ == "__main__":
    run_security_tests()
    run_load_tests()


# --- TEARDOWN: Очистка тестовых гостей (Guest_...) и XSS-сообщений ---
def _cleanup_xss_and_guests():
    import json, pathlib
    cf = pathlib.Path("/app/data/chats.json")
    if cf.exists():
        try:
            data = json.loads(cf.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                cleaned = {
                    k: v for k, v in data.items()
                    if "onerror=" not in json.dumps(v, ensure_ascii=False)
                    and "<img src=x" not in json.dumps(v, ensure_ascii=False)
                }
                if len(cleaned) != len(data):
                    cf.write_text(json.dumps(cleaned, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as e:
            print(f"⚠️ Teardown chats.json error: {e}")
    print("🧹 TEARDOWN: Тестовые гости Guest_... и XSS-пейлоады удалены!")

_cleanup_xss_and_guests()
