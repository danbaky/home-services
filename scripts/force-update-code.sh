#!/bin/bash
echo "🔧 Принудительное обновление кода мониторинга"
echo "⚠️ Это перезапустит все контейнеры!"

read -p "Продолжить? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    exit 1
fi

cd ~/homelab

echo "🛑 Останавливаем все сервисы..."
docker compose down

echo "🧹 Чистим кэш Docker..."
docker builder prune -af --filter type=regular 2>/dev/null || true
docker builder prune -af --filter type=manifest 2>/dev/null || true
docker builder prune -af --filter type=buildcache 2>/dev/null || true

echo "🗑️ Удаляем старые образы..."
docker rmi homelab-system-monitor 2>/dev/null || true
docker rmi homelab-discord-bot 2>/dev/null || true

echo "🏗️ Пересобираем образы С НУЛЯ..."
docker compose build --no-cache --pull

echo "🚀 Запускаем сервисы..."
docker compose --env-file .env up -d --force-recreate

echo ""
echo "✅ Обновление завершено!"
echo "ℹ️ Проверьте логи мониторинга:"
echo "   docker logs system-monitor | grep '🔖 Версия'"