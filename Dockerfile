# ПЛОХО: старый большой образ. В задаче 5 заменим на python:3.12-slim.
FROM python:3.9.18-bullseye

WORKDIR /app

# ПЛОХО: копируем весь контекст, включая будущий .env.
COPY . .

# ПЛОХО: зависимости старые, системные пакеты не обновляем.
RUN pip install --no-cache-dir -r requirements.txt

# ПЛОХО: USER не указан, процесс будет запущен от root.
EXPOSE 8000
CMD ["python", "app.py"]
