import json
import os
import webbrowser
from urllib.parse import urlparse

def generate_markmap(client_name, ui_knowledge):
    print(f"📊 Generating Visual Mindmap for {client_name}...")
    
    client_folder = os.path.join("output", client_name.lower().replace(" ", "_"))
    kb_folder = os.path.join(client_folder, "knowledgebase")
    os.makedirs(kb_folder, exist_ok=True)
    
    md_lines = [f"# 🌐 {client_name} UI Mindmap"]
    for url, content in ui_knowledge.items():
        path = urlparse(url).path or "/"
        md_lines.append(f"## 📄 {path}")
        
        p_data = content[0] if content else {}
        md_lines.append("### ⌨️ Inputs")
        for i in p_data.get('inputs', []): md_lines.append(f"- {i['name']} (ID: {i['id']})")
        md_lines.append("### 🖱️ Buttons")
        for b in p_data.get('buttons', []): md_lines.append(f"- {b['text']}")

    safe_md = json.dumps("\n".join(md_lines))
    html_map = f"""
    <!DOCTYPE html><html><head><meta charset="UTF-8"><title>{client_name} Map</title>
    <style>html, body {{ background: #fff; margin: 0; overflow: hidden; }} #markmap {{ width: 100vw; height: 100vh; }}</style>
    <script src="https://cdn.jsdelivr.net/npm/d3@7"></script>
    <script src="https://cdn.jsdelivr.net/npm/markmap-lib@0.17.0"></script>
    <script src="https://cdn.jsdelivr.net/npm/markmap-view@0.17.0"></script>
    </head><body><svg id="markmap"></svg><script>
        const {{ Transformer, Markmap }} = window.markmap;
        const root = new Transformer().transform({safe_md}).root;
        Markmap.create('#markmap', {{ autoFit: true }}, root);
    </script></body></html>
    """

    html_path = os.path.join(kb_folder, "app_mindmap.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_map)
    
    # In cloud environments, we might not be able to open a browser window
    # But we save it as a file.
    print(f"✅ Mindmap saved to: {html_path}")
