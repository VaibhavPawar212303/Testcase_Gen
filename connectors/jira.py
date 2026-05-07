import httpx
from .base import BaseConnector
import base64

class JiraConnector(BaseConnector):
    def __init__(self, email: str, api_token: str, domain: str):
        self.email = email.strip()
        self.api_token = api_token.strip()
        self.base_url = domain.rstrip("/")

        auth_str = f"{self.email}:{self.api_token}"
        self.auth_header = base64.b64encode(auth_str.encode()).decode()

    async def fetch_data(self, issue_key: str) -> dict:
        headers = {
            "Authorization": f"Basic {self.auth_header}",
            "Accept": "application/json"
        }

        async with httpx.AsyncClient() as client:
            url = f"{self.base_url}/rest/api/3/issue/{issue_key.strip()}"
            resp = await client.get(url, headers=headers)

            if resp.status_code != 200:
                raise Exception(f"JIRA API Error: {resp.status_code} - {resp.text}")

            data = resp.json()
            fields = data.get("fields", {})

            description = self._extract_description(fields.get("description"))
            custom_fields = [
                f"{k}: {v}"
                for k, v in fields.items()
                if k.startswith("customfield_") and v
            ]

            return {
                "title": fields.get("summary", "Unknown Title"),
                "description": description,
                "status": fields.get("status", {}).get("name", "Open"),
                "priority": fields.get("priority", {}).get("name", "Medium"),
                "assignee": fields.get("assignee", {}).get("displayName") if fields.get("assignee") else "Unassigned",
                "custom_fields": custom_fields
            }

    def _extract_description(self, desc):
        if not desc:
            return ""

        try:
            content = desc.get("content", [])
            texts = []

            for block in content:
                for item in block.get("content", []):
                    if item.get("type") == "text":
                        texts.append(item.get("text", ""))

            return " ".join(texts)
        except Exception:
            return str(desc)
