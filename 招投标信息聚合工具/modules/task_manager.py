"""
Task Manager Module
Manages tasks: persistence, scheduling, and execution state.
"""
import os
import json
import sqlite3
import threading
from datetime import datetime, timedelta
from typing import List, Optional, Callable
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from config import DB_PATH, DATA_DIR


class TaskManager:
    """Manages task creation, persistence, and scheduling."""
    
    def __init__(self):
        self.scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
        self.scheduler.start()
        self._init_db()
        self._load_tasks()
    
    def _init_db(self):
        """Initialize SQLite database."""
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                raw_query TEXT NOT NULL,
                keyword TEXT DEFAULT '',
                region TEXT DEFAULT '',
                frequency TEXT DEFAULT '',
                time_point TEXT DEFAULT '',
                time_start TEXT DEFAULT '',
                time_end TEXT DEFAULT '',
                created_at TEXT DEFAULT (datetime('now', 'localtime')),
                last_run TEXT DEFAULT '',
                status TEXT DEFAULT 'active',
                job_id TEXT DEFAULT ''
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pushed_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                title_sig TEXT NOT NULL,
                pushed_at TEXT DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (task_id) REFERENCES tasks(id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS task_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                run_time TEXT DEFAULT (datetime('now', 'localtime')),
                output_file TEXT DEFAULT '',
                item_count INTEGER DEFAULT 0,
                FOREIGN KEY (task_id) REFERENCES tasks(id)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def _load_tasks(self):
        """Load active tasks from database."""
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, raw_query, keyword, region, frequency, time_point, job_id FROM tasks WHERE status='active' AND frequency != ''"
        )
        for row in cursor.fetchall():
            task_id, raw_query, keyword, region, frequency, time_point, job_id = row
            print(f"[TaskManager] Loaded task {task_id}: {raw_query[:30]}... freq={frequency}")
        conn.close()
    
    def create_task(self, raw_query: str, keyword: str, region: str,
                    frequency: str = "", time_point: str = "",
                    time_start: str = "", time_end: str = "") -> int:
        """Create a new task in the database."""
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO tasks (raw_query, keyword, region, frequency, time_point, time_start, time_end, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'active')
        """, (raw_query, keyword, region, frequency, time_point, time_start, time_end))
        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        print(f"[TaskManager] Created task #{task_id}")
        return task_id
    
    def get_task(self, task_id: int) -> Optional[dict]:
        """Get task details."""
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tasks WHERE id=?", (task_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_all_tasks(self) -> List[dict]:
        """Get all tasks."""
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tasks ORDER BY created_at DESC")
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]
    
    def record_push(self, task_id: int, title_sigs: List[str]):
        """Record pushed items for a task."""
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        for sig in title_sigs:
            cursor.execute(
                "INSERT OR IGNORE INTO pushed_items (task_id, title_sig) VALUES (?, ?)",
                (task_id, sig)
            )
        # Update last_run
        cursor.execute(
            "UPDATE tasks SET last_run=datetime('now','localtime') WHERE id=?",
            (task_id,)
        )
        conn.commit()
        conn.close()
    
    def record_history(self, task_id: int, output_file: str, item_count: int):
        """Record execution history."""
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO task_history (task_id, output_file, item_count) VALUES (?, ?, ?)",
            (task_id, output_file, item_count)
        )
        conn.commit()
        conn.close()
    
    def get_pushed_sigs(self, task_id: int) -> set:
        """Get set of already-pushed title signatures for a task."""
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT title_sig FROM pushed_items WHERE task_id=?", (task_id,))
        sigs = {row[0] for row in cursor.fetchall()}
        conn.close()
        return sigs
    
    def get_history(self, task_id: int) -> List[dict]:
        """Get execution history for a task."""
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM task_history WHERE task_id=? ORDER BY run_time DESC",
            (task_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]
    
    def delete_task(self, task_id: int):
        """Soft-delete a task."""
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("UPDATE tasks SET status='deleted' WHERE id=?", (task_id,))
        conn.commit()
        conn.close()
    
    def update_task_job_id(self, task_id: int, job_id: str):
        """Update the APScheduler job ID for a task."""
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("UPDATE tasks SET job_id=? WHERE id=?", (job_id, task_id))
        conn.commit()
        conn.close()
    
    def schedule_task(self, task_id: int, frequency: str, time_point: str,
                      callback: Callable):
        """Schedule a recurring task with APScheduler."""
        if frequency == "daily" and time_point:
            hour, minute = time_point.split(":")
            trigger = CronTrigger(hour=int(hour), minute=int(minute), timezone="Asia/Shanghai")
            job = self.scheduler.add_job(
                callback, trigger, args=[task_id],
                id=f"task_{task_id}",
                replace_existing=True,
                name=f"Task #{task_id}: {frequency} at {time_point}"
            )
            self.update_task_job_id(task_id, job.id)
            print(f"[TaskManager] Scheduled task #{task_id}: {frequency} at {time_point}")
            return job.id
        
        elif frequency == "weekly" and time_point:
            hour, minute = time_point.split(":")
            trigger = CronTrigger(day_of_week="mon", hour=int(hour), minute=int(minute), timezone="Asia/Shanghai")
            job = self.scheduler.add_job(
                callback, trigger, args=[task_id],
                id=f"task_{task_id}",
                replace_existing=True,
            )
            self.update_task_job_id(task_id, job.id)
            print(f"[TaskManager] Scheduled task #{task_id}: {frequency} at {time_point}")
            return job.id
        
        return None
    
    def stop_task(self, task_id: int):
        """Stop a scheduled task."""
        job_id = f"task_{task_id}"
        if self.scheduler.get_job(job_id):
            self.scheduler.remove_job(job_id)
            print(f"[TaskManager] Stopped task #{task_id}")
    
    def get_scheduled_jobs(self):
        """Get all scheduled jobs info."""
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run": str(job.next_run_time) if job.next_run_time else "",
            })
        return jobs
