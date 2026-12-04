import logging
import sys

from app.core.config import settings


def setup_logging() -> logging.Logger:
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout)],
    )
    # Provider APIs may require query-string credentials. HTTP debug/info logging
    # would reveal full URLs, including signed sockets or tokens.
    for name in ("httpx", "httpcore", "httpx2", "httpcore2", "websockets"):
        logging.getLogger(name).setLevel(logging.WARNING)

    logger = logging.getLogger("smartstock")
    logger.setLevel(log_level)
    return logger


logger = setup_logging()
