import re

def clean_payload(text: str):
    if not text: return ""
    text = re.sub(r'\S+@\S+', '[EMAIL_REDACTED]', text)
    text = re.sub(r'(api_key|token|password):\s*\S+', r'\1: [REDACTED]', text)
    return text
