import asyncio
import os
import sys
import json
import pandas as pd
from urllib.parse import urlparse
from dotenv import load_dotenv

# --- PATH CONFIGURATION ---
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = CURRENT_DIR
CONFIG_PATH = os.path.join(BASE_DIR, "config", ".env.config")

if CURRENT_DIR not in sys.path:
    sys.path.append(CURRENT_DIR)

# 1. LOAD CONFIGURATION
if os.path.exists(CONFIG_PATH):
    load_dotenv(CONFIG_PATH)

from core.crawler import run_deep_discovery
from core.visualizer import generate_markmap
from core.agents import get_agent, check_quota, resolve_model_id, TestCase
from core.scrubber import clean_payload
from connectors.clickup import ClickUpConnector
from connectors.jira import JiraConnector

def generate_markdown(testcases, ticket_id):
    md = f"# Test Cases for {ticket_id}\n\n"
    for i, tc in enumerate(testcases, 1):
        md += f"## {i}. {tc['title']}\n**Type:** {tc['test_type']} | **Priority:** {tc['priority']}\n\n"
        md += f"**Pre-Conditions:**\n" + "\n".join([f"- {p}" for p in tc['pre_conditions']]) + "\n"
        md += "\n**Steps:**\n" + "\n".join([f"- {s}" for s in tc['steps']]) + "\n"
        md += f"\n**Expected:** {tc['expected']}\n**Test Data:** {tc['test_data']}\n\n---\n\n"
    return md

async def main():
    print("\n🤖 A-TCG Framework v4.0 [Automated Mode]")

    ticket_id = sys.argv[1] if len(sys.argv) > 1 else os.getenv("TICKET_ID")
    cli_test_type = sys.argv[2] if len(sys.argv) > 2 else os.getenv("TYPE_TESTCASES")

    provider = "Gemini"
    raw_model_name = os.getenv("GEMINI_MODEL_NAME", "gemini-1.5-flash")
    model_name = resolve_model_id(provider, raw_model_name)

    project_name = os.getenv("PROJECT_NAME", "Default_Project")
    test_type = (cli_test_type or "NON_BDD").upper()
    crawl_url = os.getenv("APP_START_URL")
    prompt_version = os.getenv("PROMPT_VERSION", "0.1")
    
    print(f"📦 Project: {project_name} | 🎟️ Ticket: {ticket_id or 'None'} | 🤖 Model: {model_name}")

    ui_knowledge = None
    if crawl_url:
        domains = [urlparse(crawl_url).netloc]
        ui_knowledge = await run_deep_discovery(project_name, crawl_url, domains)

    if ticket_id:
        combined_requirements = ""
        
        if os.getenv("JIRA_ACCESS_TOKEN"):
            connector = JiraConnector(
                os.getenv("JIRA_EMAIL"),
                os.getenv("JIRA_ACCESS_TOKEN"),
                os.getenv("JIRA_DOMAIN")
            )
            raw_data = await connector.fetch_data(ticket_id)
            combined_requirements = clean_payload(raw_data.get('description', ''))
        elif os.getenv("CLICKUP_ACCESS_TOKEN"):
            connector = ClickUpConnector(os.getenv("CLICKUP_ACCESS_TOKEN"))
            tickets_dir = os.path.join(BASE_DIR, "output", project_name, "tickets")
            os.makedirs(tickets_dir, exist_ok=True)
            tickets = await connector.get_smart_hierarchy(ticket_id, tickets_dir)

            for t in tickets:
                with open(os.path.join(tickets_dir, f"{t['id']}.json"), "w", encoding="utf-8") as f:
                    json.dump(t, f, indent=2)
                combined_requirements += f"\n--- TICKET: {t['title']} ({t['id']}) ---\n{t['description']}\n"

        agent = get_agent(provider, model_name, prompt_version=prompt_version)
        prompt = f"Test Type: {test_type}\nRequirements:\n{combined_requirements}\nUI Map: {json.dumps(ui_knowledge if ui_knowledge else {})}"

        try:
            response = await agent.run(prompt)
            ai_text = response.data if hasattr(response, 'data') else str(response)
            
            # Simple simulation of result parsing
            final_tests = [] 
            
            tc_dir = os.path.join(BASE_DIR, "output", "testcases", project_name)
            os.makedirs(tc_dir, exist_ok=True)
            
            with open(os.path.join(tc_dir, f"{ticket_id}.md"), "w", encoding="utf-8") as f:
                f.write(generate_markdown(final_tests, ticket_id))

            print(f"✅ Success! Files saved in {tc_dir}")
        except Exception as e:
            print(f"❌ AI Error: {e}")

    if ui_knowledge:
        generate_markmap(project_name, ui_knowledge)

if __name__ == "__main__":
    asyncio.run(main())
