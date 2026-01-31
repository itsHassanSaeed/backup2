import logging
import os
from pathlib import *





#logging Configration
log_level = os.getenv("LOG_LEVEL","INFO").upper()
SCRIPT_ROOT = os.getenv("SCRIPT_LOG_PATH","/mnt/s/cyberScripts/backup2")

logs_path = Path(SCRIPT_ROOT) / "logs"
logs_path.mkdir(parents=True, exist_ok=True)

log_file = logs_path/ "backup.log"

logger = logging.getLogger(__name__)
logger.setLevel(log_level)
formatter = logging.formatter("%(asctime)s [%(levelname)s] [pid=%(process)d] %(message)s")

file_handler = logging.FileHandler(log_file)
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

logger.propagate = False
logger.info("Logging initialized. All messages will be saved in %s", log_file)