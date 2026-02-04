import logging
import os
from pathlib import *
import shutil
import sys
from datetime import datetime
import time


def mybanner():
    print("#################################################### \n")
    print("#                                                  #\n")
    print("#                  itsHassan                       #\n")
    print("#        Backup & Recovery Automation Script       #\n")
    print("#                                                  #\n")
    print("#################################################### \n")



# phase 1 Configuration Loader

def get_env(name, required=True, default=None):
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
formatter = logging.Formatter("%(asctime)s [%(levelname)s] [pid=%(process)d] %(message)s")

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

def Traversal_Dir(source_root):
    metadata_list = []
    def traverse(current_path: Path):
        try:
            for entry in current_path.iterdir():
                resolved_entry = entry.resolve()

                if resolved_entry in DANGEROUS_PATHS:
                    logger.warning("[SKIP] Dangerous path skipped: %s", resolved_entry)
                    continue

                if not os.access(resolved_entry, os.R_OK):
                    logger.warning("[SKIP] Cannot read: %s",resolved_entry)
                    continue
                if resolved_entry.is_dir():
                    logger.info("[DIR] %s, resolved_entry")
                    traverse(resolved_entry)
                elif resolved_entry.is_file():
                    stat = resolved_entry.stat()
                    file_info = {
                        "path": resolved_entry,
                        "size": stat.st_size,
                        "mtime": stat.st_mtime,
                        "source_root": source_root
                    }
                    metadata_list.append(file_info)
                    logger.info("[FILE] %s (size=%d bytes)", resolved_entry, stat.st_size)
                elif resolved_entry.is_symlink():
                    logger.info("[SYMLINK] %s -> %s", resolved_entry, os.readlink(resolved_entry))
                else:
                    logger.info("[OTHER] %s", resolved_entry)
        except PermissionError:
            logger.warning("[SKIP] Permission denied: %s", current_path )
    traverse(source_root)
    return metadata_list

def create_backup_root(config):
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backup_root = Path(config["BACKUP_DIR"]) / "backups" / timestamp

    logger.info("Creating backup root: %s", backup_root)

    if config["DRY_RUN"]:
        logger.info("[DRY-RUN] Would create backup directory")
    else:
        backup_root.mkdir(parents=True, exist_ok=False)

    return backup_root


def backup_files(files, backup_root, config):
    logger.info("Phase 4 — Backup Creation Started")

    for src in files:
        try:
            file_path = src["path"]                # Path object
            source_root = src["source_root"]       # Path object

            relative_path = file_path.relative_to(source_root)
            dest = backup_root / relative_path

            logger.info("Preparing to back up: %s → %s", file_path, dest)

            if dest.exists():
                logger.warning("[SKIP] Destination already exists: %s", dest)
                continue

            if config["DRY_RUN"]:
                logger.info("[DRY-RUN] Would copy file")
                continue

            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file_path, dest)

            logger.info("[ACTION] Backed up file successfully")

        except PermissionError:
            logger.warning("[SKIP] Permission denied: %s", src["path"])

        except FileNotFoundError:
            logger.warning("[SKIP] File disappeared during backup: %s", src["path"])

        except Exception as e:
            logger.error("[ERROR] Failed to back up %s: %s", src, e)

    logger.info("Phase 4 complete — backup run finished")
def compression(backup_root, config):
    logger.info("Phase 5, compression is starting")
    if not config["COMPRESS"]:
        logger.info(" Compression is disabled")
        return
    archive_path = backup_root.with_suffix(".tar.gz")
    logger.info("backup directory to compress: %s", backup_root)
    logger.info("Target archive: %s", archive_path)
    
    if config["DRY_RUN"]:
        logger.info("[DRY-RUN] Would create compressed archive")
        logger.info("[DRY-RUN] Would NOT delete original backup directory")
        return
    try:
        shutil.make_archive(
            base_name=str(backup_root),
            format = "gztar",
            root_dir=backup_root.parent,
            base_dir=backup_root.name
        )
        logger.info("Compression completed successfully")

        if not archive_path.exists():
            logger.error("Archive not found after compression")
            return
        logger.info("archive verified on disk")
        shutil.rmtree(backup_root)
        logger.info("Original backup directory removed after compression")

    except Exception as e:
        logger.error("Compression failed: %s", e)
        logger.warning("Original backup directory preserved")

def Restore_backup(backup_root,config):
    if not config["RESTORE_MODE"]:
        logger.info("Restoring mode is off")
        return
    

    logger.info("[INFO] Phase 6 — Restore started")
    logger.info("[INFO] Backup root to restore: %s", backup_root)

    if config["DRY_RUN"]:
        logger.info("[DRY-RUN] Restore simulation mode — no files will be overwritten")
    
    archive_path = backup_root.with_suffix(".tar.gz")
    if archive_path.exists():
        logger.info("[INFO] Compressed backup detected: %s", archive_path)

        if config["DRY_RUN"]:
            logger.info("[DRY-RUN] Would extract archive to: %s", backup_root)
            return
        
        try:
            import tarfile
            with tarfile.open(archive_path , "r:gz") as tar:
                for member in tar.getmembers():
                    dest_path = Path(member.name)
                    if dest_path.exists():
                        logger.warning("Destination exists, not overwriting: %s", dest_path)
                        continue
                tar.extractall(path = backup_root.parent)
            logger.info("Archive retored successfully")
        except Exception as e:
            logger.error("Failed to retore archive: %s" , e)
            return
            
        else:
            # Restore from uncompressed directory
            for root, dirs, files in os.walk(backup_root):
                for f in files:
                    src_file = Path(root) / f
                    # Compute relative path from backup_root
                    rel_path = src_file.relative_to(backup_root)
                    dest_file = Path("/") / rel_path  # restore to root relative path
                    if dest_file.exists():
                        logger.warning("[SKIP] Destination exists, not overwriting: %s", dest_file)
                        continue
                    logger.info("[INFO] Restoring %s → %s", src_file, dest_file)
                    if config["DRY_RUN"]:
                        logger.info("[DRY-RUN] Would copy file")
                        continue
                    dest_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_file, dest_file)

            logger.info("[ACTION] Restore from directory completed")


def retention_cleanup(config):
    logger.info("Phase 7 — Retention & Cleanup Started")

    retention_days = config["RETENTION_DAYS"]
    backup_base = Path(config["BACKUP_DIR"]) / "backups"
    now = time.time()

    if not backup_base.exists():
        logger.warning("[SKIP] Backup base directory does not exist: %s", backup_base)
        return

    for item in backup_base.iterdir():
        try:
            # Only handle backups we created
            if config["COMPRESS"]:
                if not item.name.endswith(".tar.gz"):
                    logger.debug("[SKIP] Not a backup archive: %s", item)
                    continue
            else:
                if not item.is_dir():
                    logger.debug("[SKIP] Not a backup directory: %s", item)
                    continue

            age_days = (now - item.stat().st_mtime) / 86400

            if age_days <= retention_days:
                logger.info("[KEEP] Backup within retention: %s (%.1f days old)", item, age_days)
                continue

            logger.info("[CLEANUP] Backup expired: %s (%.1f days old)", item, age_days)

            if config["DRY_RUN"]:
                logger.info("[DRY-RUN] Would delete: %s", item)
                continue

            else:

                if item.is_dir():
                    shutil.rmtree(item)
                else:
                    item.unlink()

            logger.info("[ACTION] Deleted expired backup: %s", item)

        except Exception as e:
            logger.error("[ERROR] Failed to process retention for %s: %s", item, e)

    logger.info("Phase 7 complete — retention cleanup finished")
#Atomic func that creates file which contain PID of the running process. It prevents 2 backups at the same time
def acquire_lock(lock_path):
    try:
        # Ensure parent directory exists (non-destructive)
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return True
    except FileExistsError:
        logger.error("[FATAL] Backup already running (lock exists)")
        return False


def release_lock(lock_path):
    try:
        os.unlink(lock_path)
    except FileNotFoundError:
        pass

def main():

    logger.info("========== Backup Automation Started ==========")
    lock_path = None   # ← MUST exist before try
    try:
        


        # Phase 1 — Configuration
        logger.info("Phase 1 — Loading configuration")
        config = load_config()

        # Acquire global lock (BEFORE doing anything dangerous)
        lock_path = Path(config["BACKUP_DIR"]) / ".backup.lock"
        logger.info("Acquiring lock: %s", lock_path)

        if not acquire_lock(lock_path):
            sys.exit(1)



        # Phase 2 — Validation & Safety
        validated_sources = [validate_source_dir(src) for src in config["SOURCE_DIRS"]]
        backup_dir = validate_backup_dir(config["BACKUP_DIR"])

        for src in validated_sources:
            if backup_dir.is_relative_to(src):
                logger.error("[FATAL] Backup directory is inside source: %s", backup_dir)
                sys.exit(1)

        # Phase 3 — Traversal (Read-only)
        all_files_metadata = []
        for src in validated_sources:
            logger.info("Traversing source directory: %s", src)
            metadata = Traversal_Dir(src)
            logger.info("Discovered %d files in %s", len(metadata), src)
            all_files_metadata.extend(metadata)

        logger.info("Phase 3 complete — traversal done, metadata collected")

        # Phase 4 — Backup Creation
        logger.info("Phase 4 — Backup creation")
        backup_root = create_backup_root(config)
        backup_files(all_files_metadata, backup_root, config)

        # Phase 5 — Compression & Integrity
        logger.info("Phase 5 — Compression & integrity")
        compression(backup_root, config)

         # Phase 6 — Restore Logic
        logger.info("Phase 6 — Restore Logic")
        Restore_backup(backup_root, config)

        # Phase 7 — Retention_Cleanup Logic
        logger.info("Phase 7 — Retention_Cleanup Logic")
        retention_cleanup(config)

        logger.info("========== Backup Automation Completed ==========")


    except KeyboardInterrupt:
        logger.warning("Backup interrupted by user")

    except Exception as e:
        logger.exception("Fatal error occurred: %s", e)

    finally:
        # ALWAYS release lock
        if lock_path:
            logger.info("Releasing lock: %s", lock_path)
            release_lock(lock_path)

if __name__ == "__main__":
    mybanner()
    main()