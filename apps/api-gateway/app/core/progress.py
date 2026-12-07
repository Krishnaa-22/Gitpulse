from __future__ import annotations
import json
from app.core.config import get_settings

_memory: dict[str,dict] = {}

def _redis():
    try:
        import redis
        return redis.Redis.from_url(get_settings().redis_url, decode_responses=True, socket_connect_timeout=0.5)
    except Exception:
        return None

def set_progress(task_id: str, stage: str, percent: int, message: str, extra: dict | None=None):
    payload={"task_id":task_id,"stage":stage,"percent":percent,"message":message, **(extra or {})}
    _memory[task_id]=payload
    try:
        r=_redis(); r.setex(f"gitpulse:progress:{task_id}", 3600, json.dumps(payload)) if r else None
    except Exception: pass
    return payload

def get_progress(task_id: str):
    try:
        r=_redis(); raw=r.get(f"gitpulse:progress:{task_id}") if r else None
        if raw: return json.loads(raw)
    except Exception: pass
    return _memory.get(task_id, {"task_id":task_id,"stage":"PENDING","percent":0,"message":"Waiting for worker"})
