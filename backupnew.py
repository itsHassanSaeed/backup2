import logging
import os
from pathlib import *
import sys


# phase 1 Configuration Loader

def get_env(name, required=True, default= None):
    value = os.getenv(name, default)
    if required and not value:
        logger.error("Missing required environment variable: %s", name)
        sys.exit(1)
        return value
    
def parse_bool(value):
    return str(value).lower() in ("1", "true", "yes", "on")


def load_config():
    logger.info("Loading environment configuration")
    config = {}
    config["SOURCE_DIRS"] = [d.strip() for d in get_env("SOURCE_DIRS").split(",") if d.strip()]
    config["BACKUP_DIR"] = get_env("BACKUP_DIR")
    config["RETENTION_DAYS"] = int(get_env("RETENTION_DAYS", default="7"))
    config["DRY_RUN"] = parse_bool(get_env("DRY_RUN", default="true"))
    config["COMPRESS"] = parse_bool(get_env("COMPRESS", default="true"))
    config["RESTORE_MODE"] = parse_bool(get_env("RESTORE_MODE", default="false"))
    return config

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

# validation and safety Gates

DANGEROUS_PATHS = {Path(p) for p in ("/", "/etc", "/bin", "/sbin", "/lib", "/lib64", "/proc", "/sys", "/dev")}

def validate_source_dir(path_str):
    logger.info("Validating source directory: %s", path_str)
    path = Path(path_str).expanduser()
    try:
        resolved = path.resolve(strict=True)
    except FileNotFoundError:
        logger.error("Source path does not exist: %s" , path)
        sys.exit(1)
    if not resolved.is_dir():
        logger.error("Source path is not a directory: %s", resolved )
        sys.exit(1)
    if not os.access(resolved, os.R_OK):
        logger.error("No read permission on source directory: %s", resolved)
        sys.exit(1)
    if resolved in DANGEROUS_PATHS:
        logger.error("Dangerous source path blocked: %s", resolved)
        sys.exit(1)
    logger.info("Source directory validated: %s", resolved)
    return resolved


def validate_backup_dir(path_str):
    logger.info("Validating backup directory: %s", path_str)
    path = Path(path_str).expanduser()
    resolved = path.resolve(strict=False)
    if resolved in DANGEROUS_PATHS:
        logger.error("Dangerous backup directory blocked: %s" , resolved)
        sys.exit(1)
    if resolved.exists() and not resolved.is_dir():
        logger.error("Backup path exitst but is not a directory: %s", resolved )
        sys.exit(1)
    parent = resolved.parent
    if not parent.exists():
        logger.error("Parent directory does not exists: %s", resolved)
        sys.exit(1)
    if not os.access(parent, os.W_OK):
        logger.error("No Write permission on backup parent directory: %s", parent)
        sys.exit(1)
    
    logger.info("Backup directory validated: %s", resolved)
    return resolved 