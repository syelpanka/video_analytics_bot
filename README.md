# Video Analytics Bot

Telegram-бот для аналитики видео на естественном языке с использованием **GigaChat** (Сбер) и **PostgreSQL**.  
Бот преобразует запросы пользователя в SQL, выполняет запрос к базе данных и возвращает одно число.

## Функциональность

- Принимает вопросы на русском языке
- Генерирует SQL с помощью GigaChat
- Выполняет запрос к PostgreSQL и возвращает результат
- Один запрос → один ответ (без контекста)

## Технологии

- Python 3.11, aiogram 3.3 (асинхронный)
- PostgreSQL 16, asyncpg
- GigaChat API (Сбер)
- Docker, Docker Compose

## Предварительные требования

- Установленные [Docker](https://docs.docker.com/get-docker/) и [Docker Compose](https://docs.docker.com/compose/install/)
- Токен Telegram-бота (получить у [@BotFather](https://t.me/botfather))
- Ключ авторизации GigaChat (зарегистрироваться на [developers.sber.ru](https://developers.sber.ru))
- Файл с данными `videos.json` (скачать по [ссылке из задания](https://drive.google.com/file/d/1BZOYxhDmMGJrSbPdcQgQjh0HRzN1YZt5/view?usp=sharing))

## Быстрый старт

1. **Клонируйте репозиторий**
   ```bash
   git clone https://github.com/yourusername/video_analytics_bot.git
   cd video_analytics_bot
   ```

2. **Настройте переменные окружения**
   Скопируйте `.env.example` в `.env` и заполните своими данными:
   ```bash
   cp .env.example .env
   ```
   Пример содержимого `.env`:
   ```env
   DB_USER=postgres
   DB_PASSWORD=postgres
   DB_NAME=vab
   DB_HOST=postgres
   DB_PORT=5432
   BOT_TOKEN=ваш_токен
   GIGACHAT_CREDENTIALS=ваш_ключ
   GIGACHAT_SCOPE=GIGACHAT_API_PERS
   GIGACHAT_VERIFY_SSL_CERTS=false
   ```

3. **Запустите PostgreSQL и создайте таблицы**
   ```bash
   docker-compose up -d postgres
   docker exec -i pg_vab psql -U postgres -d vab < migrations/init.sql
   ```

4. **Загрузите данные из JSON**
   Поместите `videos.json` в корень и выполните:
   ```bash
   docker-compose run --rm loader
   ```

5. **Запустите бота**
   ```bash
   docker-compose up -d bot
   ```

6. **Проверьте логи**
   ```bash
   docker logs -f video_bot
   ```

## Примеры запросов

- Сколько всего видео?
- Сколько видео у креатора с id aca1061a-9d32-4ecf-8c3f-a2bb32d7be63 вышло с 1 ноября 2025 по 5 ноября 2025?
- Сколько видео набрало больше 100000 просмотров за всё время?
- На сколько просмотров в сумме выросли все видео 28 ноября 2025?
- Сколько разных видео получали новые просмотры 27 ноября 2025?