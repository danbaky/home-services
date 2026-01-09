# Используем официальный образ Python как базу
FROM python:3.11-slim

# Устанавливаем локаль UTF-8 для корректной работы с русским текстом
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8

# Указываем рабочую директорию внутри контейнера
WORKDIR /app

# Копируем файл зависимостей и устанавливаем их
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем основной скрипт бота
COPY bot.py .
COPY dice.py .          
COPY phrases_loader.py . 
COPY phrases/ ./phrases/

# Запускаем бота
CMD ["python", "bot.py"]