import httpx
import os
import json
from .base import BaseConnector

class ClickUpConnector(BaseConnector):
    def __init__(self, api_key):
        self.token = api_key.strip() if api_key else ""
        self.base_url = "https://api.clickup.com/api/v2"

    async def fetch_data(self, task_id: str) -> dict:
        """Fetches raw data from ClickUp API."""
        headers = {"Authorization": self.token, "Content-Type": "application/json"}
        async with httpx.AsyncClient() as client:
            url = f"{self.base_url}/task/{task_id.strip()}?include_subtasks=true"
            resp = await client.get(url, headers=headers)
            if resp.status_code != 200:
                raise Exception(f"ClickUp API Error: {resp.status_code}")
            return resp.json()

    async def get_smart_hierarchy(self, task_id: str, cache_dir: str) -> list:
        """
        Fetches hierarchy only if updates are detected compared to local cache.
        """
        print(f"📡 Checking Ticket: {task_id}")
        
        # 1. Fetch latest state from API
        api_data = await self.fetch_data(task_id)
        api_updated_ts = api_data.get("date_updated")
        
        # 2. Check Local Cache
        cache_path = os.path.join(cache_dir, f"{task_id}.json")
        local_data = None
        
        if os.path.exists(cache_path):
            with open(cache_path, "r", encoding="utf-8") as f:
                local_data = json.load(f)
            
            local_updated_ts = local_data.get("date_updated")
            
            if str(api_updated_ts) == str(local_updated_ts):
                print(f"✅ No changes detected for {task_id}. Using cached version.")
                # Even if parent hasn't changed, we still need to process its subtasks
                parent_task = local_data
            else:
                print(f"🔄 UPDATE DETECTED for {task_id}. Refreshing details...")
                parent_task = self._format_task(api_data)
        else:
            print(f"🆕 New Ticket detected: {task_id}")
            parent_task = self._format_task(api_data)

        all_tasks = [parent_task]
        
        # 3. Process Subtasks
        subtasks = api_data.get("subtasks", [])
        if subtasks:
            print(f"📂 Analyzing {len(subtasks)} subtasks...")
            for sub in subtasks:
                sub_id = sub['id']
                sub_cache_path = os.path.join(cache_dir, f"{sub_id}.json")
                
                try:
                    sub_api_raw = await self.fetch_data(sub_id)
                    sub_api_ts = sub_api_raw.get("date_updated")
                    
                    if os.path.exists(sub_cache_path):
                        with open(sub_cache_path, "r") as f:
                            sub_local = json.load(f)
                        
                        if str(sub_api_ts) == str(sub_local.get("date_updated")):
                            print(f"  ⏭️ Subtask {sub_id} unchanged. Cached.")
                            all_tasks.append(sub_local)
                            continue
                    
                    print(f"  🔄 Subtask {sub_id} is NEW or UPDATED.")
                    all_tasks.append(self._format_task(sub_api_raw))
                except Exception as e:
                    print(f"  ⚠️ Error processing subtask {sub_id}: {e}")

        return all_tasks

    def _format_task(self, data: dict) -> dict:
        """Helper to structure task data and include the timestamp for caching."""
        return {
            "id": data.get("id"),
            "date_updated": data.get("date_updated"), # Storing timestamp for future comparison
            "title": data.get("name", "Unknown"),
            "description": data.get("description", ""),
            "status": data.get("status", {}).get("status", "Open"),
            "priority": data.get("priority", {}).get("priority", "Normal") if data.get("priority") else "Normal",
            "custom_fields": [
                f"{f['name']}: {f.get('value', 'N/A')}" 
                for f in data.get("custom_fields", []) if f.get("value")
            ]
        }
