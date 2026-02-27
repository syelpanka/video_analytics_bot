import asyncio
import json
import os
from datetime import datetime, timezone
import asyncpg
from dotenv import load_dotenv

load_dotenv()

def parse_timestamp(ts_str):
    """Преобразует ISO-строку в наивный datetime (UTC, без таймзоны)."""
    if ts_str.endswith('Z'):
        ts_str = ts_str.replace('Z', '+00:00')
    dt = datetime.fromisoformat(ts_str)
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt

async def load_data():
    conn = await asyncpg.connect(
        user=os.getenv('DB_USER', 'postgres'),
        password=os.getenv('DB_PASSWORD', 'postgres'),
        database=os.getenv('DB_NAME', 'vab'),
        host=os.getenv('DB_HOST', 'localhost'),
        port=os.getenv('DB_PORT', 5432)
    )

    json_path = '/app/videos.json'
    if not os.path.exists(json_path):
        json_path = 'videos.json'

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        videos = data['videos']

    print(f"Тип data: {type(data)}")
    print(f"Ключи data: {data.keys()}")
    print(f"Количество видео: {len(videos)}")
    print(f"Загружено {len(videos)} видео из JSON")

    async with conn.transaction():
        for video in videos:
            video_created_at = parse_timestamp(video['video_created_at'])
            created_at = parse_timestamp(video['created_at'])
            updated_at = parse_timestamp(video['updated_at'])

            await conn.execute("""
                INSERT INTO videos (
                    id, creator_id, video_created_at,
                    views_count, likes_count, comments_count, reports_count,
                    created_at, updated_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                ON CONFLICT (id) DO NOTHING
            """,
                video['id'],
                video['creator_id'],
                video_created_at,
                video['views_count'],
                video['likes_count'],
                video['comments_count'],
                video['reports_count'],
                created_at,
                updated_at
            )

            for snap in video.get('snapshots', []):
                snap_created_at = parse_timestamp(snap['created_at'])
                snap_updated_at = parse_timestamp(snap['updated_at'])

                await conn.execute("""
                    INSERT INTO video_snapshots (
                        id, video_id,
                        views_count, likes_count, comments_count, reports_count,
                        delta_views_count, delta_likes_count, delta_comments_count, delta_reports_count,
                        created_at, updated_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                    ON CONFLICT (id) DO NOTHING
                """,
                    snap['id'],
                    snap['video_id'],
                    snap['views_count'],
                    snap['likes_count'],
                    snap['comments_count'],
                    snap['reports_count'],
                    snap['delta_views_count'],
                    snap['delta_likes_count'],
                    snap['delta_comments_count'],
                    snap['delta_reports_count'],
                    snap_created_at,
                    snap_updated_at
                )

    await conn.close()
    print("Данные успешно загружены")

if __name__ == '__main__':
    asyncio.run(load_data())