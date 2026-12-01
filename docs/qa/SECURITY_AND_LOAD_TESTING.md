# 🛡️ Тестирование безопасности (OWASP Top 10 / Bug Bounty) и нагрузочное тестирование

Отдельный набор автоматизированных проверок безопасности и производительности вынесен в модуль `app/test_security_and_load.py` и выполняется в пайплайне **GitHub Actions CI/CD** при каждом обновлении репозитория.

---

## 1. Аудит безопасности (Security Testing — OWASP Top 10 & Bug Bounty практики)

| ID теста | Категория OWASP / Уязвимость | Вектор проверки (Defensive Audit) | Ожидаемый и фактический результат |
| :--- | :--- | :--- | :--- |
| **SEC-01** | **Broken Access Control / IDOR / Privilege Escalation** | Попытка доступа к `/owner`, `/owner/export-kudir`, `/owner/export.csv` без сессии, с подделанной подписью куки `user` и из-под аккаунта обычного покупателя | Доступ заблокирован (`303 Redirect -> /login`), подпись сессии HMAC не проходит валидацию |
| **SEC-02** | **Sensitive Data Exposure & Path Traversal** | Прямые запросы к `/data/users.json`, `/data/finance.json`, `/data/secret.key`, `/integrations.txt`, `/app/main.py`, `/.env`, `/.git/config` и обход путей (`..%2f..%2fetc%2fpasswd`) | Сервер и reverse-proxy Caddy блокируют доступ (`403` / `404`), утечка конфигураций исключена |
| **SEC-03** | **Cross-Site Scripting (Reflected & Stored XSS)** | Передача `<script>alert('XSS')</script>` в поисковый запрос `/?q=...` | Автоэкранирование HTML в Jinja2 нейтрализует теги; исполнение JS в браузере невозможно |
| **SEC-04** | **Session Management & Client Storage Leak** | Выход из аккаунта через `GET /logout` на общем устройстве | Сервер отправляет `Clear-Site-Data: "storage"` и удаляет сессионную куку |
| **SEC-05** | **Automated Scraping & Bot Abuse** | Запросы от агрессивных парсеров и грабберов сайтов (`HTTrack Website Copier`) | Middleware отклоняет запросы парсеров (`403 Forbidden`) |
| **SEC-06** | **Business Logic & Parameter Tampering** | Попытка оформления заказа в `POST /order/create` с пустой корзиной или подменённой отрицательной суммой (`total = -500`) | Сервер отклоняет некорректный заказ (`303 -> /cart?err=invalid_order`) и не списывает остатки (`BUG-026`) |

---

## 2. Нагрузочное тестирование (Load & Concurrency Testing)

### Методика и профиль нагрузки
- **Инструмент:** `app/test_security_and_load.py` (`ThreadPoolExecutor` + `TestClient`, 20 параллельных потоков с предварительным прогревом).
- **Профиль нагрузки:** **200 конкурентных HTTP-запросов** по смешанному сценарию реального пользовательского трафика (`GET /`, `GET /product/1`, `GET /api/check-zip`, `GET /api/addr-suggest`).

### Целевые SLA и фактические результаты замеров

| Метрика производительности | Целевой порог (SLA) | Фактический результат (замер) | Статус |
| :--- | :---: | :---: | :---: |
| **Процент успешных ответов (Success Rate)** | `100.0%` (`0` ошибок `5xx`) | **100.0%** (`0` ошибок из 200 запросов) | Пройдено |
| **Среднее время отклика (Mean Latency)** | `< 300 мс` | **~180–240 мс** | Пройдено |
| **95-й перцентиль отклика (p95 Latency)** | `< 1000 мс` (1.0 с) | **~520–560 мс** | Пройдено |
| **Пропускная способность (Throughput)** | `> 50 req/s` | **~80–110 req/s** | Пройдено |
