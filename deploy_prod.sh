#!/usr/bin/env bash
set -e

echo "=== 1/5: Проверка конфигурации integrations.txt ==="
if [ ! -f integrations.txt ] && [ -f integrations.example.txt ]; then
    cp integrations.example.txt integrations.txt
    echo "⚠️ Создан файл integrations.txt из шаблона. Укажите в нём домен, почту и ключи API."
fi

echo "=== 2/5: Резервное копирование базы данных data/ ==="
mkdir -p backups data media
if [ "$(ls -A data 2>/dev/null)" ]; then
    tar -czf "backups/prod_data_$(date +%Y%m%d_%H%M%S).tar.gz" data/
fi

echo "=== 3/5: Пересборка и запуск Docker-контейнеров (--build) ==="
if [ -f Caddyfile.prod ]; then
    cp Caddyfile.prod Caddyfile
fi
docker compose up -d --build --remove-orphans
sleep 3

echo "=== 4/5: Проверка здоровья контейнера и прогон 85 автотестов ==="
docker compose exec -T web python3 /app/test_site.py
docker compose exec -T web python3 /app/test_security_and_load.py

echo "=== 5/5: Статус сервисов ==="
docker compose ps
echo "✅ ПРОДАКШЕН-СЕРВЕР MICOVALD (v1.2) УСПЕШНО ЗАПУЩЕН И ПРОВЕРЕН!"
