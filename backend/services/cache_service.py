import json
import logging
import os
import redis
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

REDIS_URL = os.getenv("REDIS_URL")
CACHE_TTL = 300

redis_client = (
    redis.Redis.from_url(
        REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=3,
        socket_timeout=3
    )
    if REDIS_URL
    else None
)


def get_cached(key):
    if redis_client is None:
        return None

    try:
        value = redis_client.get(key)

        if value is not None:
            return json.loads(value)

    except (redis.RedisError, json.JSONDecodeError):
        logger.warning("Redis cache read failed: %s", key)

    return None


def set_cached(key, data):
    if redis_client is None:
        return

    try:
        redis_client.setex(
            key,
            CACHE_TTL,
            json.dumps(data)
        )

    except (redis.RedisError, TypeError, ValueError):
        logger.warning("Redis cache write failed: %s", key)


def get_or_set_cache(key, fetch_function):
    cached_data = get_cached(key)

    if cached_data is not None:
        return cached_data

    data = fetch_function()
    set_cached(key, data)

    return data


def get_cache_status():
    if redis_client is None:
        return {
            "configured": False,
            "connected": False
        }

    try:
        redis_client.ping()

        return {
            "configured": True,
            "connected": True
        }

    except redis.RedisError:
        return {
            "configured": True,
            "connected": False
        }
