#!/usr/bin/env python3
import os
import time
import subprocess
import requests
import json
import socket
from datetime import datetime
from tenacity import retry, stop_after_attempt, wait_fixed

# === НАСТРОЙКИ ===
TELEGRAM_BOT_TOKEN = os.getenv("MONITOR_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("MONITOR_CHAT_ID")
QBITTORRENT_URL = "http://qbittorrent:8080"  # имя контейнера в Docker
QBITTORRENT_USER = "admin"
QBITTORRENT_PASS = os.getenv("QBITTORRENT_PASS")

TEMP_THRESHOLD = 75
DISK_THRESHOLD = 80
RAM_THRESHOLD = 80
CPU_LOAD_THRESHOLD = 6.0
CHECK_INTERVAL = 60

REPORT_INTERVAL = 3 * 3600  # 12 * 3600 для работы, поскольку ничего не работает сделал ниже

STATS_FILE = "/app/data/qb_stats.json"

def run_cmd(cmd):
    try:
        return subprocess.check_output(cmd, shell=True, text=True).strip()
    except:
        return None

def get_cpu_temp():
    """Ищет температуру CPU в hwmon"""
    try:
        hwmon_path = "/sys/class/hwmon"
        print(f"🔍 Поиск сенсоров в {hwmon_path}")
        for hwmon in os.listdir(hwmon_path):
            name_path = os.path.join(hwmon_path, hwmon, "name")
            if os.path.exists(name_path):
                with open(name_path, "r") as f:
                    name = f.read().strip()
                    print(f"  Найден сенсор: {name} ({hwmon})")
                    if name in ["coretemp", "k10temp", "zenpower"]:
                        temp_path = os.path.join(hwmon_path, hwmon, "temp1_input")
                        if os.path.exists(temp_path):
                            with open(temp_path, "r") as t:
                                temp_raw = t.read().strip()
                                temp = int(temp_raw) / 1000.0
                                print(f"✅ Температура: {temp}°C")
                                return round(temp, 1)
        print("❌ Подходящий сенсор CPU не найден")
        return None
    except Exception as e:
        print(f"❌ Ошибка температуры: {e}")
        return None

def get_disk_usage():
    """Читает использование диска через os.statvfs (без df)"""
    try:
        stat = os.statvfs("/")
        total = stat.f_blocks * stat.f_frsize
        free = stat.f_bavail * stat.f_frsize
        used = total - free
        disk_percent = (used / total) * 100
        print(f"💾 Диск: {disk_percent:.1f}%")
        return round(disk_percent, 1)
    except Exception as e:
        print(f"❌ Ошибка диска: {e}")
        return None

def get_ram_usage():
    """Читает использование RAM напрямую из /proc/meminfo"""
    try:
        with open("/proc/meminfo", "r") as f:
            meminfo = f.readlines()
        
        mem_total = mem_free = mem_available = None
        for line in meminfo:
            if line.startswith("MemTotal:"):
                mem_total = int(line.split()[1])  # kB
            elif line.startswith("MemFree:"):
                mem_free = int(line.split()[1])
            elif line.startswith("MemAvailable:"):
                mem_available = int(line.split()[1])
        
        if mem_total and mem_available:
            used = mem_total - mem_available
            ram_percent = (used / mem_total) * 100
            print(f"🧠 RAM: {ram_percent:.1f}%")
            return round(ram_percent, 1)
        return None
    except Exception as e:
        print(f"❌ Ошибка RAM: {e}")
        return None

def get_cpu_load():
    """Читает нагрузку CPU из /proc/loadavg"""
    try:
        with open("/proc/loadavg", "r") as f:
            loadavg = f.read().split()[0]  # первое число = нагрузка за 1 мин
        load = float(loadavg)
        print(f"⚙️ CPU load: {load}")
        return load
    except Exception as e:
        print(f"❌ Ошибка CPU: {e}")
        return None

def get_container_status():
    """Проверяет статус контейнеров через Docker API"""
    try:
        import docker as docker_sdk
        client = docker_sdk.from_env()
        
        problematic = []
        for container_name in ["qbittorrent", "discord-bot"]:
            try:
                container = client.containers.get(container_name)
                # Проверяем не только запущен ли контейнер, но и его health status
                status = container.status  # "running", "exited", etc.
                health = container.attrs.get('State', {}).get('Health', {}).get('Status')
                
                if status != "running":
                    problematic.append(f"{container_name} (down)")
                elif health and health != "healthy":
                    problematic.append(f"{container_name} (unhealthy)")
            except docker_sdk.errors.NotFound:
                problematic.append(f"{container_name} (not found)")
        
        client.close()
        return problematic
    except Exception as e:
        print(f"❌ Ошибка Docker API: {e}")
        return ["docker_api_error"]

def format_bytes(bytes_value):
    """Преобразует байты в человекочитаемый формат"""
    if bytes_value < 1024:
        return f"{bytes_value} B"
    elif bytes_value < 1024**2:
        return f"{bytes_value / 1024:.1f} KB"
    elif bytes_value < 1024**3:
        return f"{bytes_value / (1024**2):.1f} MB"
    else:
        return f"{bytes_value / (1048 ** 3):.1f} GB"




@retry(stop=stop_after_attempt(15), wait=wait_fixed(10))
def get_qbittorrent_transfer():
    """Получает трафик за сессию из qBittorrent"""
    try:
        print("📥 Запрос статистики торрентов...")
        
        # Загружаем базовые значения
        base_dl = base_up = 0
        if os.path.exists(STATS_FILE):
            with open(STATS_FILE, "r") as f:
                base = json.load(f)
                base_dl = base.get("dl", 0)
                base_up = base.get("up", 0)

        # Авторизация
        session = requests.Session()
        login_data = {"username": QBITTORRENT_USER, "password": QBITTORRENT_PASS}
        login_url = f"{QBITTORRENT_URL}/api/v2/auth/login"
        login_resp = session.post(login_url, data=login_data, timeout=10)
        print(f"🔑 Логин: {login_resp.status_code}")

        if login_resp.status_code != 200:
            print("❌ Ошибка авторизации в qBittorrent")
            return "N/A", "N/A"

        # Запрос статистики
        transfer_url = f"{QBITTORRENT_URL}/api/v2/transfer/info"
        transfer_resp = session.get(transfer_url, timeout=10)
        print(f"📊 Ответ API: {transfer_resp.status_code}")

        if transfer_resp.status_code != 200:
            print("❌ Ошибка API qBittorrent")
            return "N/A", "N/A"

        data = transfer_resp.json()
        current_dl = data["dl_info_data"]
        current_up = data["up_info_data"]

        session_dl = current_dl - base_dl
        session_up = current_up - base_up

        with open(STATS_FILE, "w") as f:
            json.dump({"dl": current_dl, "up": current_up}, f)

        dl_str = format_bytes(session_dl)
        up_str = format_bytes(session_up)
        print(f"✅ Торренты: скачано={dl_str}, отдано={up_str}")
        return dl_str, up_str

    except Exception as e:
        print(f"❌ Ошибка торрентов: {e}")
        return "N/A", "N/A"

def get_uptime():
    """Читает аптайм из /proc/uptime"""
    try:
        with open("/proc/uptime", "r") as f:
            uptime_seconds = float(f.read().split()[0])
        
        # Преобразуем в человекочитаемый формат
        days = int(uptime_seconds // 86400)
        hours = int((uptime_seconds % 86400) // 3600)
        minutes = int((uptime_seconds % 3600) // 60)
        
        parts = []
        if days > 0:
            parts.append(f"{days} day{'s' if days != 1 else ''}")
        if hours > 0:
            parts.append(f"{hours} hour{'s' if hours != 1 else ''}")
        if minutes > 0 or not parts:
            parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")
        
        uptime_str = ", ".join(parts)
        print(f"⏱️ Аптайм: {uptime_str}")
        return uptime_str
    except Exception as e:
        print(f"❌ Ошибка аптайма: {e}")
        return "N/A"

def send_telegram(message, is_alert=False):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("⚠️ Telegram не настроен")
        return
    prefix = "🚨 <b>АВАРИЯ!</b>\n" if is_alert else "ℹ️ <b>Статистика сервера</b>\n"
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data = {"chat_id": TELEGRAM_CHAT_ID, "text": prefix + message, "parse_mode": "HTML"}
    try:
        requests.post(url, data=data, timeout=10)
    except Exception as e:
        print(f"❌ Ошибка Telegram: {e}")

def check_alerts():
    alerts = []
    temp = get_cpu_temp()
    if temp and temp > TEMP_THRESHOLD:
        alerts.append(f"🔥 Температура CPU: {temp}°C")

    disk = get_disk_usage()
    if disk and disk > DISK_THRESHOLD:
        alerts.append(f"💾 Диск заполнен на {disk}%")

    ram = get_ram_usage()
    if ram and ram > RAM_THRESHOLD:
        alerts.append(f"🧠 RAM заполнена на {ram}%")

    cpu = get_cpu_load()
    if cpu and cpu > CPU_LOAD_THRESHOLD:
        alerts.append(f"⚙️ Нагрузка CPU: {cpu}")

    missing = get_container_status()
    for container in missing:
        if container == "docker_unavailable":
            alerts.append("🐳 Docker недоступен!")
        else:
            alerts.append(f"📦 Упал контейнер: {container}")

    return alerts

def send_daily_report():
    hostname = socket.gethostname()
    uptime = get_uptime() or "N/A"
    temp = get_cpu_temp() or "N/A"
    disk = get_disk_usage() or "N/A"
    ram = get_ram_usage() or "N/A"
    cpu = get_cpu_load() or "N/A"
    
    # Получаем трафик торрентов
    dl, up = get_qbittorrent_transfer()

    print("send_daily_report запущенна, текущая версия 1.4")

    report = (       
        f"🖥️ <b>Сервер: {hostname}</b>\n"
	    f"🔖 Версия: 1.6\n"
        f"Аптайм: {uptime}\n"
        f"🌡️ Температура: {temp}°C\n"
        f"📊 Диск: {disk}% | 🧠 RAM: {ram}%\n"
        f"⚙️ CPU load: {cpu}\n"
        f"📥 Скачано за сессию: {dl}\n"
        f"📤 Отдано за сессию: {up}\n"
    )
    send_telegram(report)

def main():
    print("🚀 Мониторинг запущен")
    last_report = 0
    last_alerts = set()

    while True:
        try:
            now = time.time()
            alerts = check_alerts()
            current_alerts = set(alerts)

            for alert in current_alerts - last_alerts:
                send_telegram(alert, is_alert=True)
                print(f"🚨 Алерт: {alert}")

            last_alerts = current_alerts

            if now - last_report > REPORT_INTERVAL:
                send_daily_report()
                last_report = now

            time.sleep(CHECK_INTERVAL)
        except Exception as e:
            print(f"🔥 ФАТАЛЬНАЯ ОШИБКА: {e}")
            time.sleep(60)  # ждём минуту и перезапускаемся



if __name__ == "__main__":
    main()
