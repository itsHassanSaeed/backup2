Backup & Recovery Automation Script (Python)
📌 Overview

This repository contains a production-safe Backup & Recovery Automation script written in Python.

It is designed for:

Linux systems

Cron-based automation

Safe backups with dry-run, locking, compression, and retention

Explicit, controlled restore operations

The script follows real-world DevOps and SRE practices:

Environment-driven configuration

Strict safety validation

Observable execution via structured logs

Idempotent behavior (safe re-runs)

🎯 What This Script Does
Backup Mode (default)

Reads one or more source directories

Traverses them read-only

Creates a timestamped backup

Preserves directory structure

Optionally compresses backups

Optionally deletes old backups (retention policy)

Prevents concurrent runs using a lock file

Restore Mode (explicit)

Restores data from a selected backup

Never overwrites files silently

Fully supports dry-run for safe testing

Requires explicit enablement

🧠 Design Principles

Nothing destructive happens silently

Dry-run first, always

Restore is treated as seriously as backup

Cron-safe and failure-aware

Readable logs over silent success

This script is designed to behave predictably under automation.

📂 Directory Structure
Project Layout
backup-and-recovery/
├── backup.py              # Main automation script
├── logs/
│   └── backup.log         # Execution logs
├── README.md              # Documentation

Backup Output Structure (Example)
/mnt/s/backups/
├── backups/
│   ├── 2026-01-30_11-15-42/
│   ├── 2026-01-31_02-00-01.tar.gz
│   └── .backup.lock

⚙️ Configuration (Environment Variables)

All configuration is done via environment variables.
No hardcoded paths.

Variable	Required	Description
SOURCE_DIRS	✅	Comma-separated directories to back up
BACKUP_DIR	✅	Destination directory for backups
DRY_RUN	❌	true / false (default: true)
COMPRESS	❌	Compress backup after creation
RETENTION_DAYS	❌	Delete backups older than N days
RESTORE_MODE	❌	Enable restore logic
LOG_LEVEL	❌	INFO, DEBUG, ERROR
Example Configuration
export SOURCE_DIRS="/home/user/data,/etc/nginx"
export BACKUP_DIR="/mnt/s/backups"
export DRY_RUN=true
export COMPRESS=true
export RETENTION_DAYS=7

🧪 Dry-Run Mode (IMPORTANT)

Dry-run mode simulates all operations without modifying the filesystem.

When DRY_RUN=true:

No directories are created

No files are copied

No backups are deleted

No compression happens

Logs clearly indicate simulated actions:

[DRY-RUN] Would copy file
[DRY-RUN] Would delete backup


Always run dry-run before real execution.

▶️ Running the Script Manually
python3 backup.py

Recommended First Run
DRY_RUN=true python3 backup.py

🔁 Restore Mode (Explicit & Safe)

Restore mode is disabled by default.

To enable restore:

export RESTORE_MODE=true

Restore Behavior

Never overwrites files silently

Fully logged

Dry-run supported

This mirrors real disaster-recovery procedures, not shortcuts.

⏱️ Cron Automation Example
Daily Backup at 2:00 AM
0 2 * * * \
SOURCE_DIRS="/home/user/data" \
BACKUP_DIR="/mnt/s/backups" \
DRY_RUN=false \
COMPRESS=true \
RETENTION_DAYS=7 \
/usr/bin/python3 /mnt/s/cyberScripts/backup\ and\ recovery/backup.py >> \
/mnt/s/cyberScripts/backup\ and\ recovery/logs/cron.log 2>&1

Why Cron Works Safely Here

Lock file prevents overlapping executions

Logs capture all stdout and stderr

Script is idempotent

🔒 Locking & Concurrency Safety

A lock file is created inside BACKUP_DIR

If another instance is running, the script exits safely

Lock is released on completion or crash

This prevents:

Corrupted backups

Overlapping cron runs

🧹 Retention Policy

If RETENTION_DAYS is set:

Backups older than N days are deleted

Latest backup is never removed

All deletions are logged

Fully supported in dry-run mode

🧠 What Recruiters Should Notice

Phase-based architecture

Safety-first mindset

Clear, observable logging

Environment-driven configuration

Restore logic included (rare in hobby scripts)

Cron-ready production design

This is production thinking, not a toy script.

⚠️ Important Warnings

Never disable dry-run on first execution

Never point BACKUP_DIR inside SOURCE_DIRS

Test restore mode only in isolated environments

👤 Author

itsHassan

Focused on:

Automation engineering

Linux systems

Python for operations

Production-grade scripting
