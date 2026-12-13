import logging
from logging.handlers import RotatingFileHandler
import os

os.makedirs("logs", exist_ok=True)

db_logger = logging.getLogger("database")
db_logger.setLevel(logging.ERROR)
db_handler = RotatingFileHandler("logs/db_errors.log", maxBytes=10*1024*1024, backupCount=5)
db_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
db_logger.addHandler(db_handler)

api_logger = logging.getLogger("api")
api_logger.setLevel(logging.ERROR)
api_handler = RotatingFileHandler("logs/api_errors.log", maxBytes=10*1024*1024, backupCount=5)
api_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
api_logger.addHandler(api_handler)