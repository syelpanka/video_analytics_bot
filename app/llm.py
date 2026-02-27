import os
import logging
from gigachat import GigaChat
from gigachat.models import Chat, Messages, MessagesRole
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """
Ты помощник, который преобразует вопросы пользователя в SQL-запросы для PostgreSQL.
У нас есть две таблицы:

1. videos:
   - id (UUID) - идентификатор видео
   - creator_id (UUID) - идентификатор автора
   - video_created_at (timestamp) - дата публикации видео
   - views_count (bigint) - итоговое количество просмотров
   - likes_count (bigint) - итоговое количество лайков
   - comments_count (bigint) - итоговое количество комментариев
   - reports_count (bigint) - итоговое количество жалоб
   - created_at (timestamp) - дата добавления записи
   - updated_at (timestamp) - дата обновления записи

2. video_snapshots:
   - id (UUID) - идентификатор снапшота
   - video_id (UUID) - ссылка на видео
   - views_count (bigint) - просмотры на момент снапшота
   - likes_count (bigint) - лайки на момент снапшота
   - comments_count (bigint) - комментарии на момент снапшота
   - reports_count (bigint) - жалобы на момент снапшота
   - delta_views_count (bigint) - изменение просмотров с прошлого снапшота
   - delta_likes_count (bigint) - изменение лайков
   - delta_comments_count (bigint) - изменение комментариев
   - delta_reports_count (bigint) - изменение жалоб
   - created_at (timestamp) - время снапшота
   - updated_at (timestamp) - время обновления записи

Пользователь задаёт вопрос на русском языке. Ответом должен быть ТОЛЬКО SQL-запрос (без пояснений), который вернёт одно число.

ВАЖНЫЕ ПРАВИЛА РАБОТЫ С ДАТАМИ:
- Если нужно найти записи за определённый месяц, используй полуоткрытый интервал:
  WHERE video_created_at >= 'YYYY-MM-01' AND video_created_at < 'YYYY-MM-01' + INTERVAL '1 month'
- Для одного дня используй:
  WHERE video_created_at >= 'YYYY-MM-DD' AND video_created_at < 'YYYY-MM-DD' + INTERVAL '1 day'
- НИКОГДА не используй BETWEEN для интервалов, содержащих время, так как это может исключать записи последнего дня.
- Даты в вопросах могут быть в форматах: "июнь 2025", "28 ноября 2025", "с 1 по 5 ноября 2025". Преобразуй их в формат YYYY-MM-DD, учитывая границы интервалов.

Примеры запросов:

- "Сколько всего видео есть в системе?" -> SELECT COUNT(*) FROM videos;

- "Сколько видео у креатора с id aca1061a-9d32-4ecf-8c3f-a2bb32d7be63 вышло с 1 ноября 2025 по 5 ноября 2025?" -> SELECT COUNT(*) FROM videos WHERE creator_id = 'aca1061a-9d32-4ecf-8c3f-a2bb32d7be63' AND video_created_at >= '2025-11-01' AND video_created_at < '2025-11-06';

- "Сколько видео набрало больше 100000 просмотров за всё время?" -> SELECT COUNT(*) FROM videos WHERE views_count > 100000;

- "На сколько просмотров в сумме выросли все видео 28 ноября 2025?" -> SELECT SUM(delta_views_count) FROM video_snapshots WHERE created_at >= '2025-11-28' AND created_at < '2025-11-29';

- "Сколько разных видео получали новые просмотры 27 ноября 2025?" -> SELECT COUNT(DISTINCT video_id) FROM video_snapshots WHERE created_at >= '2025-11-27' AND created_at < '2025-11-28' AND delta_views_count > 0;

- "Какое суммарное количество просмотров набрали все видео, опубликованные в июне 2025 года?" -> SELECT SUM(views_count) FROM videos WHERE video_created_at >= '2025-06-01' AND video_created_at < '2025-07-01';

Все идентификаторы UUID передаются точно как в вопросе.
"""

async def ask_gigachat(user_question: str) -> str | None:
    """
    Отправляет запрос к GigaChat и возвращает сгенерированный SQL.
    """
    credentials = os.getenv('GIGACHAT_CREDENTIALS')
    scope = os.getenv('GIGACHAT_SCOPE', 'GIGACHAT_API_PERS')
    verify_ssl = os.getenv('GIGACHAT_VERIFY_SSL_CERTS', 'true').lower() == 'true'

    if not credentials:
        logging.error("GIGACHAT_CREDENTIALS not set")
        return None

    try:
        client = GigaChat(
            credentials=credentials,
            scope=scope,
            verify_ssl_certs=verify_ssl,
            model="GigaChat"
        )

        messages = [
            Messages(role=MessagesRole.SYSTEM, content=SYSTEM_PROMPT),
            Messages(role=MessagesRole.USER, content=user_question)
        ]

        response = await client.achat(Chat(messages=messages))

        if response.choices and response.choices[0].message:
            sql = response.choices[0].message.content.strip()
            if sql.upper().startswith(('SELECT', 'WITH')):
                return sql
            else:
                logging.warning(f"GigaChat вернул не-SQL: {sql}")
                return None
        else:
            logging.warning("Пустой ответ от GigaChat")
            return None

    except Exception as e:
        logging.error(f"Ошибка при обращении к GigaChat: {e}")
        return None