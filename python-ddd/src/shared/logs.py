"""日志初始化：根 logger 级别取自 config（log_level）；uvicorn 日志一并落文件。

业务代码直接 `logging.getLogger(__name__)`。文件按天命名：logs/yyyy-mm-dd.log，
跨天后写新文件，保留最近 14 天。每条日志带 [req_id]，由请求日志中间件注入。
"""

import logging
from contextvars import ContextVar
from datetime import date
from pathlib import Path

LOG_DIR = Path("logs")
_FORMAT = "%(asctime)s %(levelname)s %(name)s [%(req_id)s] %(message)s"

# 当前请求的 req_id：RequestLoggingMiddleware 设置，业务日志随之带上同一编号
REQUEST_ID: ContextVar[str] = ContextVar("req_id", default="-")

# uvicorn 自带 handler 只到控制台，把同一文件 handler 也挂上去；
# uvicorn.error 会向 uvicorn 传播，挂了会重复写两遍
UVICORN_LOGGERS = ("uvicorn", "uvicorn.access")


class _ReqIdFilter(logging.Filter):
    """把 req_id 注入每条日志记录；不在请求上下文时为 "-"。"""

    def filter(self, record: logging.LogRecord) -> bool:
        record.req_id = REQUEST_ID.get()
        return True


class DatedFileHandler(logging.FileHandler):
    """按天命名的日志文件：文件名即日期，跨天后写新文件。

    shortcut: 跨天在下一条日志落地时切换（无定时器），保留最近 backup_count 天
    """

    def __init__(self, directory: Path, backup_count: int = 14) -> None:
        self._directory = directory
        self._backup_count = backup_count
        self._date = date.today()
        super().__init__(self._current_path(), encoding="utf-8")
        self._cleanup_old()

    def _current_path(self) -> Path:
        return self._directory / f"{self._date:%Y-%m-%d}.log"

    def emit(self, record: logging.LogRecord) -> None:
        today = date.today()
        if today != self._date:
            self._date = today
            if self.stream:
                self.stream.close()
                self.stream = None
            self.baseFilename = str(self._current_path())
            self._cleanup_old()
        super().emit(record)

    def _cleanup_old(self) -> None:
        for old in sorted(self._directory.glob("*.log"))[: -self._backup_count]:
            old.unlink(missing_ok=True)


def setup_logging(level: str) -> None:
    """幂等：重复调用只更新级别、DatedFileHandler 恒为一个。"""
    logging.basicConfig(level=level.upper(), format=_FORMAT)
    logging.getLogger().setLevel(level.upper())

    # 请求日志由 RequestLoggingMiddleware 统一记录，关掉 uvicorn 自带 access 噪音
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

    LOG_DIR.mkdir(exist_ok=True)
    req_filter = _ReqIdFilter()
    # shortcut: 多 worker 写同一文件有竞态，届时改走平台采集并移除文件 handler
    file_handler = DatedFileHandler(LOG_DIR)
    file_handler.setFormatter(logging.Formatter(_FORMAT))
    file_handler.addFilter(req_filter)
    for name in (None, *UVICORN_LOGGERS):
        logger = logging.getLogger(name)
        logger.handlers = [
            h for h in logger.handlers if not isinstance(h, DatedFileHandler)
        ]
        logger.addHandler(file_handler)
    for handler in logging.getLogger().handlers:
        if not any(isinstance(f, _ReqIdFilter) for f in handler.filters):
            handler.addFilter(req_filter)
