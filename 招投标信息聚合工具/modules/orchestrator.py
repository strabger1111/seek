"""
Orchestrator Module
Coordinates the full pipeline: parse -> scrape -> clean -> generate.
"""
import os
import threading
from datetime import datetime
from typing import List, Optional

from modules.intent_parser import parse_intent, ParsedIntent
from modules.scraper.base import BidItem
from modules.scraper.cebpub import CebPubServiceScraper
from modules.scraper.site_adapters import CcgpScraper, OkcisScraper
from modules.cleaner import ContentCleaner
from modules.doc_generator import DocumentGenerator
from modules.sample_data import generate_sample_data
from modules.task_manager import TaskManager


class Orchestrator:
    """Orchestrates the full bid aggregation pipeline."""
    
    def __init__(self):
        self.task_manager = TaskManager()
        self._running_tasks = {}
        self._lock = threading.Lock()
    
    def parse_query(self, raw_query: str) -> ParsedIntent:
        """Parse a natural language query."""
        return parse_intent(raw_query)
    
    def execute_scrape(self, keyword: str, region: str = "",
                        time_range_start: str = None,
                        time_range_end: str = None,
                        use_mock: bool = False) -> List[BidItem]:
        """Execute scraping across all configured sites."""
        all_items = []
        
        if use_mock:
            # Use sample data for demonstration
            start = datetime.fromisoformat(time_range_start) if time_range_start else None
            end = datetime.fromisoformat(time_range_end) if time_range_end else None
            items = generate_sample_data(keyword, region, start, end)
            all_items.extend(items)
        else:
            # Real scraping
            scrapers = [
                CebPubServiceScraper(),
                CcgpScraper(),
                OkcisScraper(),
            ]
            
            for scraper in scrapers:
                try:
                    items = scraper.search(keyword, region, max_pages=2)
                    all_items.extend(items)
                except Exception as e:
                    print(f"[Orchestrator] Error with {scraper.name}: {e}")
                    continue
            
            # If no real results, fall back to sample data
            if not all_items:
                print("[Orchestrator] No real results, falling back to sample data...")
                start = datetime.fromisoformat(time_range_start) if time_range_start else None
                end = datetime.fromisoformat(time_range_end) if time_range_end else None
                items = generate_sample_data(keyword, region, start, end)
                all_items.extend(items)
        
        return all_items
    
    def process(self, raw_query: str, use_mock: bool = False) -> dict:
        """Full pipeline: parse -> scrape -> clean -> generate -> return result."""
        print(f"\n{'='*60}")
        print(f"[Orchestrator] Processing: '{raw_query}'")
        print(f"{'='*60}")
        
        # 1. Parse
        intent = self.parse_query(raw_query)
        
        # 2. Scrape
        time_start = intent.time_range[0].isoformat() if intent.time_range else None
        time_end = intent.time_range[1].isoformat() if intent.time_range else None
        
        items = self.execute_scrape(
            keyword=intent.keyword,
            region=intent.region,
            time_range_start=time_start,
            time_range_end=time_end,
            use_mock=use_mock,
        )
        
        # 3. Clean & filter
        cleaned = ContentCleaner.process(items, intent.keyword, intent.region)
        
        # 4. Generate document
        time_info = ""
        if intent.time_range:
            time_info = f"{intent.time_range[0].strftime('%Y-%m-%d')} 至 {intent.time_range[1].strftime('%Y-%m-%d')}"
        
        filepath = DocumentGenerator.generate(
            cleaned, raw_query, intent.keyword, intent.region, time_info
        )
        
        # 5. Handle scheduling
        task_id = None
        if intent.frequency:
            task_id = self.task_manager.create_task(
                raw_query=raw_query,
                keyword=intent.keyword,
                region=intent.region,
                frequency=intent.frequency,
                time_point=intent.time_point,
                time_start=time_start,
                time_end=time_end,
            )
            
            # Schedule the task
            self.task_manager.schedule_task(
                task_id, intent.frequency, intent.time_point,
                lambda tid: self._scheduled_execute(tid)
            )
            
            # Record initial push
            sigs = [item.title[:30] for item in cleaned]
            self.task_manager.record_push(task_id, sigs)
        
        # Record history for immediate task
        if not intent.frequency and task_id:
            self.task_manager.record_history(task_id, filepath, len(cleaned))
        
        result = {
            "success": True,
            "raw_query": raw_query,
            "keyword": intent.keyword,
            "region": intent.region,
            "time_info": time_info,
            "frequency": intent.frequency,
            "time_point": intent.time_point,
            "items_count": len(cleaned),
            "output_file": filepath,
            "task_id": task_id,
            "items": [item.to_dict() for item in cleaned],
        }
        
        print(f"[Orchestrator] Done. {len(cleaned)} items -> {os.path.basename(filepath)}")
        return result
    
    def _scheduled_execute(self, task_id: int):
        """Execute a scheduled task (only new/not-yet-pushed items)."""
        print(f"\n[Orchestrator] Running scheduled task #{task_id}")
        
        task = self.task_manager.get_task(task_id)
        if not task:
            print(f"[Orchestrator] Task #{task_id} not found")
            return
        
        # Get already-pushed signatures
        pushed_sigs = self.task_manager.get_pushed_sigs(task_id)
        
        # Execute scrape
        items = self.execute_scrape(
            keyword=task["keyword"],
            region=task["region"],
            use_mock=True,  # Use mock for scheduled tasks in demo
        )
        
        # Clean & filter
        cleaned = ContentCleaner.process(items, task["keyword"], task["region"])
        
        # Filter to only new items
        new_items = []
        new_sigs = []
        for item in cleaned:
            sig = item.title[:30]
            if sig not in pushed_sigs:
                new_items.append(item)
                new_sigs.append(sig)
        
        if not new_items:
            print(f"[Orchestrator] No new items for task #{task_id}")
            return
        
        # Generate document with only new items
        time_info = ""
        if task["time_start"] and task["time_end"]:
            time_info = f"{task['time_start'][:10]} 至 {task['time_end'][:10]}"
        
        filepath = DocumentGenerator.generate(
            new_items, task["raw_query"], task["keyword"], task["region"], time_info
        )
        
        # Record push & history
        self.task_manager.record_push(task_id, new_sigs)
        self.task_manager.record_history(task_id, filepath, len(new_items))
        
        print(f"[Orchestrator] Scheduled task #{task_id}: {len(new_items)} new items -> {os.path.basename(filepath)}")
    
    def get_task_status(self, task_id: int) -> Optional[dict]:
        """Get task status and history."""
        task = self.task_manager.get_task(task_id)
        if not task:
            return None
        
        history = self.task_manager.get_history(task_id)
        task["history"] = history
        return task
    
    def get_all_tasks(self) -> List[dict]:
        """Get all tasks with history."""
        return self.task_manager.get_all_tasks()
    
    def delete_task(self, task_id: int):
        """Delete/cancel a task."""
        self.task_manager.stop_task(task_id)
        self.task_manager.delete_task(task_id)
    
    def get_scheduled_jobs(self):
        """Get info about scheduled jobs."""
        return self.task_manager.get_scheduled_jobs()
