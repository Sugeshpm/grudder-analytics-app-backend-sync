from logtail import LogtailHandler
import logging
import traceback
from app.config.env import LOGGER_SOURCE_TOKEN
import logging
from logtail import LogtailHandler

def custom_logger() -> logging.Logger:
    logtail_handler = LogtailHandler(source_token=LOGGER_SOURCE_TOKEN)

    console_handler = logging.StreamHandler()

    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    logtail_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logger = logging.getLogger("app_logger")
    logger.setLevel(logging.INFO)

    logger.handlers = []


    logger.addHandler(logtail_handler)
    logger.addHandler(console_handler)

    return logger  



