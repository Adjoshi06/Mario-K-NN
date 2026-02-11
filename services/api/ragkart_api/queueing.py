from __future__ import annotations

from collections.abc import Callable

from redis import Redis
from rq import Queue

from ragkart_domain.settings import settings


class QueueClient:
    def __init__(self) -> None:
        self.mode = settings.queue_mode
        self.redis = None
        self.queue = None
        if self.mode == "rq":
            self.redis = Redis.from_url(settings.redis_url)
            self.queue = Queue("ragkart", connection=self.redis)

    def enqueue(self, func: Callable[..., None] | str, *args, **kwargs):
        if self.mode == "rq" and self.queue is not None:
            return self.queue.enqueue(func, *args, **kwargs)
        if isinstance(func, str):
            module_path, attr = func.rsplit(".", maxsplit=1)
            module = __import__(module_path, fromlist=[attr])
            target = getattr(module, attr)
            return target(*args, **kwargs)
        return func(*args, **kwargs)


queue_client = QueueClient()