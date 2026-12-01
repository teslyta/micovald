# 🛡️ Отчёт по тестированию безопасности (OWASP Top 10 / Bug Bounty практики)

Автоматизированный аудит безопасности реализован в модуле `app/test_security_and_load.py` (`run_security_tests()`) и запускается при каждом обновлении кода в **GitHub Actions CI/CD**.

---

## 1. Матрица проверок безопасности (OWASP Top 10)

| ID | Категория OWASP / Класс уязвимости | Вектор проверки (Defensive Audit) | Ожидаемый и фактический результат |
| :--- | :--- | :--- | :--- |
| **SEC-01** | **A01: Broken Access Control / IDOR / Privilege Escalation** | Попытка доступа к `/owner`, `/owner/export-kudir`, `/owner/export.csv` без авторизации, с подделанной подписью куки `user` и из-под аккаунта обычного покупателя (`role="user"`) | Доступ заблокирован (`303 Redirect -> /login`), подпись сессии HMAC-SHA256 отклоняет модифицированные токены |
| **SEC-02** | **A02 / A05: Sensitive Data Exposure & Path Traversal** | Прямые HTTP-запросы к `/data/users.json`, `/data/finance.json`, `/data/chats.json`, `/data/secret.key`, `/integrations.txt`, `/app/main.py`, `/.env`, `/.git/config`, а также попытка обхода каталогов (`/media/..%2f..%2fetc%2fpasswd`) | Приложение и reverse-proxy Caddy блокируют доступ (`403` / `404`), утечка конфигураций и баз исключена |
| **SEC-03** | **A03: Injection (Reflected & Stored XSS)** | Передача вредоносной нагрузки `<script>alert('XSS')</script>` в строку поиска `/?q=...` | Автоэкранирование HTML в шаблонизаторе Jinja2 нейтрализует теги; выполнение произвольного JS в браузере невозможно |
| **SEC-04** | **A07: Identification & Authentication Failures (Session Leak)** | Выход пользователя из аккаунта (`GET /logout`) на общем или публичном устройстве | Сервер возвращает заголовок `Clear-Site-Data: "storage"` и удаляет сессионную куку `user` |
| **SEC-05** | **Automated Threats / Anti-Scraping Abuse** | Запросы от агрессивных парсеров и грабберов сайтов (`HTTrack 3.49 Website Copier`) | Защитное middleware блокирует автоматическое выкачивание сайта (`403 Forbidden`) |
| **SEC-06** | **A04: Insecure Design (Business Logic / Parameter Tampering)** | Попытка оформления заказа в `POST /order/create` с пустой корзиной (`cart_json=[]`) или отрицательной суммой (`total=-500`) | Сервер отклоняет некорректный запрос (`303 Redirect -> /cart?err=invalid_order`) и не изменяет складские остатки |

---

## 2. Выявленная и закрытая уязвимость в ходе аудита

В процессе первичного прогона набора `SEC-01` – `SEC-06` была выявлена реальная бизнес-логическая уязвимость **`BUG-026` (Parameter Tampering в `POST /order/create`)**: при прямой отправке POST-запроса в обход клиентской валидации браузера сервер не проверял положительность итоговой суммы (`total > 0`) и непустой состав корзины.  
Уязвимость устранена на уровне бэкенда (`app/main.py`), после чего повторный прогон `SEC-06` подтвердил её полное закрытие.
