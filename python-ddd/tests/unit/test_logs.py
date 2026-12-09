import logging
from datetime import date, timedelta

from shared.logs import DatedFileHandler, setup_logging


def test_setup_logging_sets_level(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    setup_logging("warning")
    assert logging.getLogger().level == logging.WARNING


def test_setup_logging_writes_dated_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    setup_logging("info")
    logging.getLogger("test.logs").info("hello file")
    log_file = tmp_path / "logs" / f"{date.today():%Y-%m-%d}.log"
    assert log_file.read_text(encoding="utf-8").strip().endswith("hello file")


def test_dated_file_handler_rolls_over(tmp_path):
    handler = DatedFileHandler(tmp_path)
    logger = logging.getLogger("test.rollover")
    logger.addHandler(handler)
    try:
        # 模拟进程跨天：把日期拨回昨天，下一条日志应落到今天的文件
        handler._date = date.today() - timedelta(days=1)
        logger.warning("new day")
        log_file = tmp_path / f"{date.today():%Y-%m-%d}.log"
        assert "new day" in log_file.read_text(encoding="utf-8")
    finally:
        logger.removeHandler(handler)
        handler.close()
