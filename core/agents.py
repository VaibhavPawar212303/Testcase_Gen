import os
import re
import yaml
import requests
import difflib
from openai import OpenAI
from pydantic import create_model, Field, BaseModel
from typing import List, Any
from pydantic_ai import Agent
from pydantic_ai.models.gemini import GeminiModel
from pydantic_ai.models.openai import OpenAIModel
from pydantic_ai.models.anthropic import AnthropicModel
from dotenv import load_dotenv

load_dotenv()

def get_prompt_config(version="0.1"):
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        root_dir = os.path.dirname(os.path.dirname(current_dir))
        yaml_path = os.path.join(root_dir, "prompt_setup", "prompts.yaml")

        if not os.path.exists(yaml_path):
            return {"system_prompt": "You are a QA assistant.", "Prompt_version": "0.1"}

        with open(yaml_path, 'r', encoding='utf-8') as f:
            prompts_data = yaml.safe_load(f)
            
        for entry in prompts_data:
            if str(entry.get("Prompt_version")) == str(version):
                return entry
        
        return prompts_data[0]
    except Exception as e:
        print(f"❌ Error loading dynamic prompt config: {e}")
        return None

def sanitize_model_id(model_name: str) -> str:
    clean = str(model_name).lower().strip()
    clean = re.sub(r"[\s._]+", "-", clean)
    clean = re.sub(r"[^a-z0-9-]", "", clean)
    return clean

def list_models(provider: str) -> List[str]:
    fallbacks = {
        "Gemini": ["gemini-1.5-flash", "gemini-1.5-flash-latest", "gemini-1.5-pro", "gemini-2.0-flash-exp"],
        "OpenAI": ["gpt-4o", "gpt-4o-mini", "o1-preview"],
        "Anthropic": ["claude-3-5-sonnet-latest", "claude-3-haiku-20240307"]
    }
    return fallbacks.get(provider, [])

def resolve_model_id(provider: str, user_input: str) -> str:
    valid_ids = list_models(provider)
    sanitized_user = sanitize_model_id(user_input)

    if sanitized_user in valid_ids:
        return sanitized_user

    closest = difflib.get_close_matches(sanitized_user, valid_ids, n=1, cutoff=0.3)
    if closest:
        return closest[0]

    return sanitized_user

def check_quota(provider: str, model_name: str) -> bool:
    return True

def get_agent(provider: str, model_name: str, prompt_version="0.1"):
    config = get_prompt_config(prompt_version)
    system_prompt = config.get("system_prompt")
    resolved_id = resolve_model_id(provider, model_name)
    
    if provider == "Gemini":
        model = GeminiModel(resolved_id)
    elif provider == "OpenAI":
        model = OpenAIModel(resolved_id)
    elif provider == "Anthropic":
        model = AnthropicModel(resolved_id)
    else:
        raise ValueError(f"Unsupported provider: {provider}")
    
    return Agent(
        model=model, 
        system_prompt=system_prompt
    )

class TestCase(BaseModel):
    test_type: str
    priority: str
    pre_conditions: List[str]
    title: str
    steps: List[str]
    expected: str
    test_data: Any
