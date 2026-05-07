import asyncio
import json
import os
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from scrapling import Fetcher

def extract_page_details(html, current_url, allowed_domains):
    soup = BeautifulSoup(html, 'html.parser')
    inputs = []
    for inp in soup.find_all(['input', 'textarea', 'select']):
        if inp.get('type') == 'hidden': continue
        label = (inp.get('placeholder') or inp.get('name') or inp.get('id') or 'input').replace('\n', ' ').strip()
        inputs.append({"name": label, "id": inp.get('id', ''), "type": inp.get('type', 'text')})
    
    buttons = []
    for btn in soup.find_all(['button', 'summary']):
        text = btn.get_text().replace('\n', ' ').strip()
        if text:
            buttons.append({"text": text, "id": btn.get('id', ''), "tag": btn.name})
    
    found_urls = []
    for a in soup.find_all('a', href=True):
        href = a['href']
        full_url = urljoin(current_url, href)
        parsed_url = urlparse(full_url)
        clean_url = f"{parsed_url.scheme}://{parsed_url.netloc}{parsed_url.path}".rstrip('/')
        if any(domain in clean_url for domain in allowed_domains):
            found_urls.append(clean_url)
            
    return {"inputs": inputs, "buttons": buttons}, found_urls

async def run_deep_discovery(client_name, default_url, allowed_domains, max_pages=10):
    # --- STEP 1: PATH SETUP ---
    client_folder = os.path.join("output", client_name.lower().replace(" ", "_"))
    kb_folder = os.path.join(client_folder, "knowledgebase")
    os.makedirs(kb_folder, exist_ok=True)
    json_path = os.path.join(kb_folder, "app_knowledge_base.json")

    app_knowledge = {}
    start_url = default_url

    # Automated Logic via Env
    choice = os.getenv("CRAWLER_OPTION", "1").strip()

    if os.path.exists(json_path):
        with open(json_path, 'r', encoding='utf-8') as f:
            app_knowledge = json.load(f)

        if choice == '1':
            print(f"🚀 [Scrapling] Using existing Knowledge Base ({len(app_knowledge)} pages).")
            return app_knowledge
        elif choice == '3':
            app_knowledge = {}
        elif choice == '4':
            start_url = os.getenv("APP_START_URL", default_url).strip()
            allowed_domains = [urlparse(start_url).netloc]
            app_knowledge = {}

    to_visit = [start_url.rstrip('/')]
    visited = set(app_knowledge.keys()) 
    new_pages_count = 0

    print(f"🛰️ [Scrapling] Discovery Engine started (Max Pages: {max_pages})...")
    
    # Initialize Scrapling Fetcher
    # We use StealthFetcher if available, or stay with Fetcher
    fetcher = Fetcher(headless=True)

    while to_visit and (len(app_knowledge) + new_pages_count) < max_pages:
        current_url = to_visit.pop(0).rstrip('/')
        
        if current_url in app_knowledge and choice != '2':
            continue
        if current_url in visited and current_url not in app_knowledge: 
            continue
        
        visited.add(current_url)

        print(f"🔍 Analyzing: {current_url}")
        try:
            # Run in thread to avoid blocking the event loop since Scrapling is sync
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(None, lambda: fetcher.get(current_url))
            
            if response.status_code != 200:
                print(f"⚠️ Failed to fetch {current_url}: {response.status_code}")
                continue

            data, internal_urls = extract_page_details(response.text, current_url, allowed_domains)
            app_knowledge[current_url] = [data]
            new_pages_count += 1

            for url in internal_urls:
                if url not in visited and url not in app_knowledge and url not in to_visit:
                    if not any(ext in url for ext in ['.pdf', '.jpg', '.png', '.zip', '.css', '.js']):
                        to_visit.append(url)
        except Exception as e:
            print(f"❌ Error during Scrapling fetch: {e}")

    # --- STEP 4: SAVE ---
    if new_pages_count > 0:
        with open(json_path, "w", encoding='utf-8') as f:
            json.dump(app_knowledge, f, indent=2, ensure_ascii=False)
        print(f"✅ KB Synchronized. {new_pages_count} new pages added via Scrapling.")
    
    return app_knowledge
