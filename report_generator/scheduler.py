"""Report scheduling module using cron expressions or intervals."""

import logging
import signal
import time
import threading
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


class ReportScheduler:
    """Schedule report generation using cron expressions or fixed intervals."""

    def __init__(self):
        self.jobs: List[Dict[str, Any]] = []
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def add_job(
        self,
        name: str,
        func: Callable,
        cron_expr: Optional[str] = None,
        interval_minutes: Optional[int] = None,
        kwargs: Optional[Dict] = None,
    ) -> Dict:
        """Add a scheduled job.

        Args:
            name: Job identifier
            func: Callable to execute
            cron_expr: Cron expression (e.g., '0 9 * * 1' for Mon 9AM)
            interval_minutes: Fixed interval in minutes (alternative to cron)
            kwargs: Arguments to pass to func
        """
        if not cron_expr and not interval_minutes:
            raise ValueError("Either cron_expr or interval_minutes must be provided")

        job = {
            "name": name,
            "func": func,
            "cron_expr": cron_expr,
            "interval_minutes": interval_minutes,
            "kwargs": kwargs or {},
            "last_run": None,
            "next_run": None,
            "run_count": 0,
            "status": "scheduled",
        }

        # Calculate next run
        job["next_run"] = self._calculate_next_run(job)
        self.jobs.append(job)

        logger.info(f"Job '{name}' scheduled. Next run: {job['next_run']}")
        return {
            "name": name,
            "next_run": str(job["next_run"]),
            "schedule": cron_expr or f"every {interval_minutes} minutes",
        }

    def _calculate_next_run(self, job: Dict) -> datetime:
        """Calculate the next run time for a job."""
        now = datetime.now()

        if job["cron_expr"]:
            try:
                from croniter import croniter
                cron = croniter(job["cron_expr"], now)
                return cron.get_next(datetime)
            except ImportError:
                logger.warning("croniter not installed. Falling back to interval.")
                return now + timedelta(minutes=job.get("interval_minutes", 60))
        else:
            return now + timedelta(minutes=job["interval_minutes"])

    def run_once(self, job_name: Optional[str] = None) -> List[Dict]:
        """Run job(s) immediately. If no name given, run all due jobs."""
        results = []

        for job in self.jobs:
            if job_name and job["name"] != job_name:
                continue

            result = self._execute_job(job)
            results.append(result)

        return results

    def _execute_job(self, job: Dict) -> Dict:
        """Execute a single job."""
        logger.info(f"Executing job: {job['name']}")
        start_time = datetime.now()

        try:
            result = job["func"](**job["kwargs"])
            job["last_run"] = start_time
            job["run_count"] += 1
            job["next_run"] = self._calculate_next_run(job)
            job["status"] = "completed"

            return {
                "name": job["name"],
                "status": "success",
                "started_at": str(start_time),
                "duration_seconds": (datetime.now() - start_time).total_seconds(),
                "run_count": job["run_count"],
                "next_run": str(job["next_run"]),
                "result": result,
            }
        except Exception as e:
            job["status"] = "failed"
            logger.error(f"Job '{job['name']}' failed: {e}")
            return {
                "name": job["name"],
                "status": "error",
                "error": str(e),
                "started_at": str(start_time),
            }

    def start(self, max_iterations: Optional[int] = None):
        """Start the scheduler loop (blocking or limited iterations)."""
        self._running = True
        iteration = 0

        logger.info(f"Scheduler started with {len(self.jobs)} job(s)")
        print(f"\n📅 Scheduler started with {len(self.jobs)} job(s)")
        for job in self.jobs:
            print(f"  • {job['name']}: next run at {job['next_run']}")
        print()

        try:
            while self._running:
                if max_iterations and iteration >= max_iterations:
                    break

                now = datetime.now()
                for job in self.jobs:
                    if job["next_run"] and now >= job["next_run"]:
                        result = self._execute_job(job)
                        print(f"  ✓ {result['name']}: {result['status']}")
                        iteration += 1

                if self._running and (not max_iterations or iteration < max_iterations):
                    time.sleep(1)

        except KeyboardInterrupt:
            logger.info("Scheduler stopped by user")
            print("\n⏹ Scheduler stopped")

        self._running = False

    def stop(self):
        """Stop the scheduler."""
        self._running = False

    def list_jobs(self) -> List[Dict]:
        """List all scheduled jobs with their status."""
        return [
            {
                "name": j["name"],
                "schedule": j["cron_expr"] or f"every {j['interval_minutes']} min",
                "status": j["status"],
                "last_run": str(j["last_run"]) if j["last_run"] else None,
                "next_run": str(j["next_run"]) if j["next_run"] else None,
                "run_count": j["run_count"],
            }
            for j in self.jobs
        ]

    def get_summary(self) -> str:
        """Get a human-readable summary of scheduled jobs."""
        lines = ["📅 Scheduled Reports:", ""]
        for j in self.jobs:
            schedule = j["cron_expr"] or f"every {j['interval_minutes']} min"
            status_icon = "✅" if j["status"] == "completed" else "⏳" if j["status"] == "scheduled" else "❌"
            lines.append(f"  {status_icon} {j['name']} ({schedule})")
            if j["next_run"]:
                lines.append(f"     Next: {j['next_run']}")
            if j["last_run"]:
                lines.append(f"     Last: {j['last_run']} (runs: {j['run_count']})")
        return "\n".join(lines)
