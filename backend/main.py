from fastapi import FastAPI, HTTPException, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import asyncio
import httpx
import json
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import os
import traceback

app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "A-TCG Python Backend is running"}

# Try to import scrapling or crawl4ai, but provide fallbacks
try:
    from scrapling import Fetcher
    HAS_SCRA_LING = True
except ImportError:
    HAS_SCRA_LING = False

try:
    from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
    HAS_CRAWL4AI = True
except ImportError:
    HAS_CRAWL4AI = False

class DiscoveryRequest(BaseModel):
    url: str
    max_pages: Optional[int] = 10

@app.get("/api/py/health")
async def health_check():
    return {
        "status": "ok",
        "scrapling": HAS_SCRA_LING,
        "crawl4ai": HAS_CRAWL4AI,
        "mode": "standalone"
    }

async def basic_fetch(url: str):
    async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        response = await client.get(url, headers=headers)
        return response.text, response.status_code

async def fetch_page_content(url: str):
    """Internal helper to fetch content using available engines"""
    html_content = ""
    fetch_method = "basic"

    if HAS_CRAWL4AI:
        try:
            browser_config = BrowserConfig(headless=True, java_script_enabled=True)
            run_config = CrawlerRunConfig(
                cache_mode=CacheMode.BYPASS,
                wait_until="domcontentloaded",
                delay_before_return_html=1.5,
                check_robots_txt=False
            )
            async with AsyncWebCrawler(config=browser_config) as crawler:
                result = await crawler.arun(url=url, config=run_config)
                if result and result.success:
                    html_content = result.html
                    fetch_method = "crawl4ai"
        except: pass

    if not html_content and HAS_SCRA_LING:
        try:
            fetcher = Fetcher(headless=True)
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = asyncio.get_event_loop()
            
            response = await loop.run_in_executor(None, lambda: fetcher.get(url))
            if response and response.status_code == 200:
                html_content = response.text
                fetch_method = "scrapling"
        except: pass

    if not html_content:
        html_content, status = await basic_fetch(url)
        fetch_method = "httpx"
        if status != 200:
            raise Exception(f"Fetch failed with status {status}")

    return html_content, fetch_method

@app.get("/api/py/discover/stream")
async def discover_stream(url: str, max_pages: int = 5):
    async def event_generator():
        visited = set()
        queue = [url]
        count = 0
        domain = urlparse(url).netloc

        yield f"data: {json.dumps({'event': 'info', 'message': f'Initializing discovery suite for {url}'})}\n\n"

        while queue and count < max_pages:
            current_url = queue.pop(0)
            if current_url in visited:
                continue
            
            visited.add(current_url)
            count += 1
            
            yield f"data: {json.dumps({'event': 'fetching', 'url': current_url, 'index': count})}\n\n"
            
            try:
                html_content, method = await fetch_page_content(current_url)
                soup = BeautifulSoup(html_content, 'html.parser')
                title = soup.title.string.strip() if soup.title else "Untitled"
                
                inputs = []
                for inp in soup.find_all(['input', 'textarea', 'select']):
                    if inp.get('type') == 'hidden': continue
                    inputs.append({"type": inp.get('type', 'text'), "id": inp.get('id', '') or inp.get('name', '')})
                
                buttons = []
                for btn in soup.find_all(['button']):
                    text = btn.get_text().strip()
                    if text: buttons.append({"text": text})

                yield f"data: {json.dumps({
                    'event': 'success', 
                    'url': current_url, 
                    'title': title, 
                    'method': method,
                    'inputs_count': len(inputs),
                    'buttons_count': len(buttons),
                    'links_found': len(soup.find_all('a', href=True))
                })}\n\n"

                # Extract links for crawling
                for a in soup.find_all('a', href=True):
                    href = a['href']
                    full_url = urljoin(current_url, href)
                    if urlparse(full_url).netloc == domain and full_url not in visited and full_url not in queue:
                        if len(queue) < 50: # Cap queue size
                            queue.append(full_url)

            except Exception as e:
                yield f"data: {json.dumps({'event': 'error', 'url': current_url, 'message': str(e)})}\n\n"
            
            await asyncio.sleep(0.5)

        yield f"data: {json.dumps({'event': 'done', 'visited_total': len(visited)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.post("/api/py/discover")
async def discover_page(request: DiscoveryRequest):
    print(f"DEBUG: Discovery requested for: {request.url}")
    try:
        html_content, fetch_method = await fetch_page_content(request.url)
        soup = BeautifulSoup(html_content, 'html.parser')
        title = soup.title.string if soup.title else "Untitled Page"
        
        inputs = []
        for inp in soup.find_all(['input', 'textarea', 'select']):
            if inp.get('type') == 'hidden': continue
            inputs.append({
                "type": inp.get('type', 'text'),
                "id": inp.get('id', '') or inp.get('name', ''),
                "placeholder": (inp.get('placeholder') or inp.get('name') or '').strip()
            })
            
        buttons = []
        for btn in soup.find_all(['button']):
            text = btn.get_text().strip()
            if text:
                buttons.append({
                    "text": text,
                    "id": btn.get('id', '')
                })

        domain = urlparse(request.url).netloc
        links = []
        for a in soup.find_all('a', href=True):
            href = a['href']
            full_url = urljoin(request.url, href)
            if domain in full_url:
                links.append(full_url)

        return {
            "title": title.strip() if title else "Untitled",
            "url": request.url,
            "fetch_method": fetch_method,
            "inputs": inputs,
            "buttons": buttons,
            "links": list(set(links))[:20]
        }
    except Exception as e:
        # Return detailed error for frontend visibility
        return {
            "error": True,
            "detail": str(e),
            "traceback": traceback.format_exc()
        }
