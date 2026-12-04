# ХОРОШО: небольшой официальный образ из условия лабораторной.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# ХОРОШО: обновляем системные пакеты и удаляем списки apt из слоя.
RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

# ХОРОШО: отдельный пользователь и записываемая папка для SQLite.
RUN groupadd --gid 10001 appgroup \
    && useradd --uid 10001 --gid 10001 --no-create-home \
       --shell /usr/sbin/nologin appuser \
    && mkdir -p /app/data \
    && chown 10001:10001 /app/data

# ХОРОШО: зависимости копируются отдельно.
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir --only-binary=:all: -r requirements.txt

# ХОРОШО: копируем только нужные приложению файлы.
COPY app.py config.py ./
COPY templates/ ./templates/

USER 10001:10001

EXPOSE 8000
CMD ["python", "app.py"]
