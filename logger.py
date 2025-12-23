###############################################################
#
# Description:
#     This module contains functions used to write information
#     to a log file.
#     
###############################################################

import logging
import os
import glob
from logging.handlers import TimedRotatingFileHandler
from datetime import datetime, timedelta


class Logger:
    _logger = None  # Singleton instance

    @staticmethod
    def get_logger(
        log_dir: str = "logs",
        log_name: str = "Cogsdale",
        keep_days: int = 100
    ) -> logging.Logger:
        """
        Return a singleton logger that logs to a daily rotating file.
        Automatically deletes log files older than `keep_days`.
        """
        if Logger._logger:
            return Logger._logger

        # Ensure log directory exists
        os.makedirs(log_dir, exist_ok=True)

        # Log file path (today's log)
        log_file = os.path.join(
            log_dir, f"{log_name}_{datetime.now().strftime('%Y-%m-%d')}.log"
        )

        # Create and configure logger
        logger = logging.getLogger("Cogsdale")
        logger.setLevel(logging.DEBUG)
        logger.propagate = False

        # Log format
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(message)s",
            "%Y-%m-%d %H:%M:%S",
        )

        # File handler - rotate daily
        file_handler = TimedRotatingFileHandler(
            filename=log_file,
            when="midnight",
            interval=1,
            backupCount=keep_days,
            encoding="utf-8",
        )
        file_handler.suffix = "%Y-%m-%d"
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        # 🧹 Delete old logs manually (older than keep_days)
        Logger._cleanup_old_logs(log_dir, log_name, keep_days)

        Logger._logger = logger
        return logger

    @staticmethod
    def _cleanup_old_logs(log_dir: str, log_name: str, keep_days: int):
        """
        Delete log files older than `keep_days`.
        """
        cutoff_date = datetime.now() - timedelta(days=keep_days)
        log_pattern = os.path.join(log_dir, f"{log_name}_*.log")

        for file_path in glob.glob(log_pattern):
            try:
                # Extract date from filename (e.g. app_2025-10-18.log)
                basename = os.path.basename(file_path)
                date_str = basename.replace(f"{log_name}_", "").replace(".log", "")
                file_date = datetime.strptime(date_str, "%Y-%m-%d")

                if file_date < cutoff_date:
                    os.remove(file_path)
            except Exception:
                pass  # Skip files with invalid names
