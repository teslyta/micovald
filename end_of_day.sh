#!/usr/bin/env bash
set -e
echo "=== 0/4: Пересборка и перезапуск Docker-контейнера ==="
docker compose up -d --build web
sleep 3
echo "=== 1/4: Запуск 85 автотестов и аудита безопасности ==="
docker compose exec -T web python3 /app/test_site.py
docker compose exec -T web python3 /app/test_security_and_load.py
echo "=== 2/4: Пересъёмка актуальных скриншотов (ПК и Смартфон) ==="
python3 make_shots.py
echo "=== 3/4: Сборка презентационного PDF-отчёта и обновление README ==="
python3 make_pdf.py
echo "=== 4/4: Локальный бэкап и отправка на GitHub ==="
./save.sh "End of day automated report, fresh PC/Mobile screenshots & QA verification"
echo "✅ ИТОГОВЫЙ ОТЧЁТ ДНЯ ГОТОВ И ОТПРАВЛЕН НА GITHUB!"
