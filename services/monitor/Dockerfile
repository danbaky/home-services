FROM python:3.11-slim-bookworm 

ENV LANG=C.UTF-8 LC_ALL=C.UTF-8
ENV PYTHONUNBUFFERED=1


WORKDIR /app

# Устанавливаем ТОЛЬКО Python-зависимости
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем код
COPY system_monitor.py .
# lm-sensors НЕ устанавливаем — будем использовать альтернативу
CMD ["python", "system_monitor.py"]