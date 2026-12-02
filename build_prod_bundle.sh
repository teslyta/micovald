#!/usr/bin/env bash
set -e

PROD_DIR="$HOME/micovald_prod"
PROD_TAR="$HOME/micovald_prod.tar.gz"

echo "=== 1/4: Подготовка чистой папки продакшена $PROD_DIR ==="
TMP_KEEP="/tmp/micovald_prod_keep_$$"
mkdir -p "$TMP_KEEP" "$PWD/backups"
if [ -d "$PROD_DIR" ]; then
    tar -czf "$PWD/backups/prod_state_$(date +%Y%m%d_%H%M%S).tar.gz" -C "$PROD_DIR" . 2>/dev/null || true
    echo "📦 Создан резервный снимок текущего прод-состояния в backups/"
fi
[ -f "$PROD_DIR/integrations.txt" ] && cp "$PROD_DIR/integrations.txt" "$TMP_KEEP/"
[ -d "$PROD_DIR/data" ] && [ "$(ls -A "$PROD_DIR/data" 2>/dev/null)" ] && cp -r "$PROD_DIR/data" "$TMP_KEEP/"
rm -rf "$PROD_DIR"
mkdir -p "$PROD_DIR"

# Копируем только необходимые для работы продакшена файлы (без git, кэша, тестов скриншотов и локальных бэкапов)
cp -r app "$PROD_DIR/"
cp -r media "$PROD_DIR/"
mkdir -p "$PROD_DIR/data" "$PROD_DIR/backups"
[ -d data ] && cp -rn data/* "$PROD_DIR/data/" 2>/dev/null || true

for f in Dockerfile docker-compose.yml Caddyfile Caddyfile.prod requirements.txt integrations.example.txt; do
    [ -f "$f" ] && cp "$f" "$PROD_DIR/"
done
# В боевом docker-compose.yml выставляем стандартные порты 80 и 443 для Caddyfile.prod
if [ -f "$PROD_DIR/docker-compose.yml" ]; then
    sed -i 's/"8888:443"/"443:443"/g; s/# - "8889:80"/- "80:80"/g; s/"8889:80"/"80:80"/g' "$PROD_DIR/docker-compose.yml"
fi

# Очищаем временные кэши Python внутри прод-папки
find "$PROD_DIR" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true

echo "=== 2/4: Генерация единого скрипта старта ./start_prod.sh ==="
cat << 'STARTEOF' > "$PROD_DIR/start_prod.sh"
#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

echo "=== 1/5: Проверка Docker и Docker Compose ==="
if ! command -v docker >/dev/null 2>&1; then
    echo "❌ Docker не установлен. Установите Docker (curl -fsSL https://docker.com | sh) и повторите запуск."
    exit 1
fi

echo "=== 2/5: Проверка файла настроек integrations.txt ==="
if [ ! -f integrations.txt ]; then
    cp integrations.example.txt integrations.txt
    echo "ℹ️ Создан файл integrations.txt из шаблона. При необходимости впишите в него домен и API-ключи."
fi

echo "=== 3/5: Резервная копия базы данных data/ ==="
mkdir -p backups data media
if [ "$(ls -A data 2>/dev/null)" ]; then
    tar -czf "backups/data_backup_$(date +%Y%m%d_%H%M%S).tar.gz" data/
fi

echo "=== 4/5: Сборка и запуск контейнеров MICOVALD (v1.2) ==="
if [ -f Caddyfile.prod ] && grep -q "SITE_DOMAIN=" integrations.txt 2>/dev/null && ! grep -q "SITE_DOMAIN=example.com" integrations.txt 2>/dev/null; then
    cp Caddyfile.prod Caddyfile
fi
docker compose up -d --build --remove-orphans
sleep 4

echo "=== 5/5: Автоматическая проверка работоспособности и безопасности (88 проверок) ==="
docker compose exec -T web python3 /app/test_site.py
docker compose exec -T web python3 /app/test_security_and_load.py

echo ""
echo "=================================================================="
echo "✅ ПРОДАКШЕН-СЕРВЕР MICOVALD УСПЕШНО ЗАПУЩЕН И ПРОВЕРЕН!"
echo "🌐 Локальный / IP вход (HTTP):  http://127.0.0.1:8889 (или http://<IP_СЕРВЕРА>:8889)"
echo "🔒 Локальный / IP вход (HTTPS): https://127.0.0.1:8888"
echo "🔑 Вход владельца:              /login  ->  /owner"
echo "=================================================================="
STARTEOF
chmod +x "$PROD_DIR/start_prod.sh"

echo "=== 3/4: Создание памятки README_PROD.txt внутри папки ==="
cat << 'DOCEOF' > "$PROD_DIR/README_PROD.txt"
================================================================================
MICOVALD (v1.2) — ИНСТРУКЦИЯ ПО ЗАПУСКУ НА БОЕВОМ СЕРВЕРЕ
================================================================================
1. Перенесите эту папку (или архив micovald_prod.tar.gz) на сервер (Beget / Timeweb).
   Если переносили архивом, распакуйте его:
   tar -xzf micovald_prod.tar.gz -C ~

2. Перейдите в папку проекта:
   cd ~/micovald_prod

3. (Опционально) Заполните свои ключи в integrations.txt:
   cp integrations.example.txt integrations.txt
   nano integrations.txt

4. Запустите сайт одной командой:
   ./start_prod.sh

5. Как зайти на сайт после запуска:
   - По домену (если указан в integrations.txt): https://ваш-домен.ru
   - По IP-адресу сервера: http://<IP_СЕРВЕРА>:8889
   - Кабинет владельца (заказы, склад, КУДиР): /login -> /owner
================================================================================
DOCEOF

[ -f "$TMP_KEEP/integrations.txt" ] && cp "$TMP_KEEP/integrations.txt" "$PROD_DIR/"
[ -d "$TMP_KEEP/data" ] && cp -rf "$TMP_KEEP/data/"* "$PROD_DIR/data/" 2>/dev/null || true
rm -rf "$TMP_KEEP"

echo "=== 4/4: Упаковка в переносимый архив $PROD_TAR ==="
tar -czf "$PROD_TAR" -C "$HOME" "micovald_prod"

echo ""
echo "✅ ГОТОВО!"
echo "📁 Папка продакшена создана: $PROD_DIR"
echo "📦 Архив для переноса на сервер: $PROD_TAR"
echo "🚀 Внутри находится единый скрипт запуска: $PROD_DIR/start_prod.sh"
