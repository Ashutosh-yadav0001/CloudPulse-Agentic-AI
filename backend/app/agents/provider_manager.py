import os
from pathlib import Path
from dotenv import load_dotenv

# Ensure .env is loaded
load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env")

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import httpx

try:
    import logfire
    HAS_LOGFIRE = True
except ImportError:
    HAS_LOGFIRE = False

class LLMProvider(ABC):
    @abstractmethod
    async def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 1000
    ) -> Dict[str, Any]:
        pass

class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or os.getenv('OPENAI_API_KEY', '')
        self.model = model or os.getenv('OPENAI_MODEL', 'gpt-4o-mini')

    async def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 1000
    ) -> Dict[str, Any]:
        if not self.api_key:
            return {
                'content': '', 'prompt_tokens': 0, 'completion_tokens': 0,
                'total_tokens': 0, 'cost_usd': 0.0, 'provider': 'openai',
                'model': self.model, 'error': 'No API key configured'
            }
        url = 'https://api.openai.com/v1/chat/completions'
        headers = {'Authorization': f'Bearer {self.api_key}', 'Content-Type': 'application/json'}
        payload = {
            'model': self.model,
            'messages': [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_prompt}],
            'temperature': temperature,
            'max_tokens': max_tokens
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                content = data['choices'][0]['message']['content']
                usage = data.get('usage', {})
                p_tokens = usage.get('prompt_tokens', 0)
                c_tokens = usage.get('completion_tokens', 0)
                cost = (p_tokens * 0.00000015) + (c_tokens * 0.00000060)
                if HAS_LOGFIRE:
                    try:
                        logfire.info("OpenAI LLM Completed", model=self.model, prompt_tokens=p_tokens, completion_tokens=c_tokens, cost_usd=round(cost, 6))
                    except Exception:
                        pass
                return {
                    'content': content, 'prompt_tokens': p_tokens, 'completion_tokens': c_tokens,
                    'total_tokens': usage.get('total_tokens', 0), 'cost_usd': round(cost, 6),
                    'provider': 'openai', 'model': self.model
                }
            return {
                'content': '', 'prompt_tokens': 0, 'completion_tokens': 0,
                'total_tokens': 0, 'cost_usd': 0.0, 'provider': 'openai',
                'model': self.model, 'error': f'OpenAI error {resp.status_code}: {resp.text}'
            }

class GroqProvider(LLMProvider):
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or os.getenv('GROQ_API_KEY', '') or os.getenv('GROQ_API_KEY_FALLBACK', '')
        self.model = model or os.getenv('GROQ_MODEL', 'openai/gpt-oss-20b')

    async def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 1000
    ) -> Dict[str, Any]:
        if not self.api_key:
            return {
                'content': '', 'prompt_tokens': 0, 'completion_tokens': 0,
                'total_tokens': 0, 'cost_usd': 0.0, 'provider': 'groq',
                'model': self.model, 'error': 'No Groq API key configured. Set GROQ_API_KEY in .env'
            }
        url = 'https://api.groq.com/openai/v1/chat/completions'
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        payload = {
            'model': self.model,
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt}
            ],
            'temperature': temperature,
            'max_tokens': max_tokens
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, headers=headers, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    content = data['choices'][0]['message']['content']
                    usage = data.get('usage', {})
                    p_tokens = usage.get('prompt_tokens', 0)
                    c_tokens = usage.get('completion_tokens', 0)
                    if HAS_LOGFIRE:
                        try:
                            logfire.info("Groq LLM Completed", model=self.model, prompt_tokens=p_tokens, completion_tokens=c_tokens)
                        except Exception:
                            pass
                    return {
                        'content': content, 'prompt_tokens': p_tokens, 'completion_tokens': c_tokens,
                        'total_tokens': usage.get('total_tokens', 0), 'cost_usd': 0.0,
                        'provider': 'groq', 'model': self.model
                    }
                return {
                    'content': '', 'prompt_tokens': 0, 'completion_tokens': 0,
                    'total_tokens': 0, 'cost_usd': 0.0, 'provider': 'groq',
                    'model': self.model, 'error': f'Groq API error {resp.status_code}: {resp.text}'
                }
        except Exception as e:
            return {
                'content': '', 'prompt_tokens': 0, 'completion_tokens': 0,
                'total_tokens': 0, 'cost_usd': 0.0, 'provider': 'groq',
                'model': self.model, 'error': f'Groq connection error: {e}'
            }

class GeminiProvider(LLMProvider):
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or os.getenv('GEMINI_API_KEY', '')
        self.model = model or os.getenv('GEMINI_MODEL', 'gemini-1.5-flash')

    async def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 1000
    ) -> Dict[str, Any]:
        if not self.api_key:
            return {
                'content': '', 'prompt_tokens': 0, 'completion_tokens': 0,
                'total_tokens': 0, 'cost_usd': 0.0, 'provider': 'gemini',
                'model': self.model, 'error': 'No Gemini API key configured. Set GEMINI_API_KEY in .env'
            }
        url = f'https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}'
        payload = {
            'system_instruction': {'parts': [{'text': system_prompt}]},
            'contents': [{'parts': [{'text': user_prompt}]}],
            'generationConfig': {'temperature': temperature, 'maxOutputTokens': max_tokens}
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get('candidates', [])
                    text = ''
                    if candidates:
                        parts = candidates[0].get('content', {}).get('parts', [])
                        if parts:
                            text = parts[0].get('text', '')
                    usage = data.get('usageMetadata', {})
                    p_tokens = usage.get('promptTokenCount', 0)
                    c_tokens = usage.get('candidatesTokenCount', 0)
                    cost = (p_tokens * 0.000000075) + (c_tokens * 0.00000030)
                    if HAS_LOGFIRE:
                        try:
                            logfire.info("Gemini LLM Completed", model=self.model, prompt_tokens=p_tokens, completion_tokens=c_tokens, cost_usd=round(cost, 6))
                        except Exception:
                            pass
                    return {
                        'content': text, 'prompt_tokens': p_tokens, 'completion_tokens': c_tokens,
                        'total_tokens': usage.get('totalTokenCount', 0), 'cost_usd': round(cost, 6),
                        'provider': 'gemini', 'model': self.model
                    }
                return {
                    'content': '', 'prompt_tokens': 0, 'completion_tokens': 0,
                    'total_tokens': 0, 'cost_usd': 0.0, 'provider': 'gemini',
                    'model': self.model, 'error': f'Gemini error {resp.status_code}: {resp.text}'
                }
        except Exception as e:
            return {
                'content': '', 'prompt_tokens': 0, 'completion_tokens': 0,
                'total_tokens': 0, 'cost_usd': 0.0, 'provider': 'gemini',
                'model': self.model, 'error': f'Gemini connection error: {e}'
            }

class AzureOpenAIProvider(LLMProvider):
    def __init__(self, endpoint: Optional[str] = None, api_key: Optional[str] = None, deployment: Optional[str] = None):
        self.endpoint = endpoint or os.getenv('AZURE_OPENAI_ENDPOINT', '')
        self.api_key = api_key or os.getenv('AZURE_OPENAI_API_KEY', '')
        self.deployment = deployment or os.getenv('AZURE_OPENAI_DEPLOYMENT', 'gpt-4o-mini')

    async def generate_response(self, system_prompt: str, user_prompt: str, temperature: float = 0.2, max_tokens: int = 1000) -> Dict[str, Any]:
        if not self.endpoint or not self.api_key:
            return {'content': '', 'prompt_tokens': 0, 'completion_tokens': 0, 'total_tokens': 0, 'cost_usd': 0.0, 'provider': 'azure_openai', 'model': self.deployment, 'error': 'Azure OpenAI not configured'}
        url = self.endpoint.rstrip('/') + f'/openai/deployments/{self.deployment}/chat/completions?api-version=2024-02-15-preview'
        headers = {'api-key': self.api_key, 'Content-Type': 'application/json'}
        payload = {'messages': [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_prompt}], 'temperature': temperature, 'max_tokens': max_tokens}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                usage = data.get('usage', {})
                return {'content': data['choices'][0]['message']['content'], 'prompt_tokens': usage.get('prompt_tokens', 0), 'completion_tokens': usage.get('completion_tokens', 0), 'total_tokens': usage.get('total_tokens', 0), 'cost_usd': 0.0, 'provider': 'azure_openai', 'model': self.deployment}
            return {'content': '', 'prompt_tokens': 0, 'completion_tokens': 0, 'total_tokens': 0, 'cost_usd': 0.0, 'provider': 'azure_openai', 'model': self.deployment, 'error': resp.text}

class OllamaProvider(LLMProvider):
    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None):
        self.base_url = base_url or os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11434')
        self.model = model or os.getenv('OLLAMA_MODEL', 'qwen2.5:1.5b')

    async def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 1000
    ) -> Dict[str, Any]:
        """Generate a complete response from Ollama."""
        url = self.base_url.rstrip('/') + '/api/generate'
        payload = {
            'model': self.model,
            'system': system_prompt,
            'prompt': user_prompt,
            'options': {'temperature': temperature, 'num_predict': max_tokens},
            'stream': False,
        }
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                resp = await client.post(url, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    p_eval = data.get('prompt_eval_count', 0)
                    c_eval = data.get('eval_count', 0)
                    if HAS_LOGFIRE:
                        try:
                            logfire.info("Ollama LLM Completed", model=self.model, prompt_tokens=p_eval, completion_tokens=c_eval)
                        except Exception:
                            pass
                    return {
                        'content': data.get('response', ''),
                        'prompt_tokens': p_eval,
                        'completion_tokens': c_eval,
                        'total_tokens': p_eval + c_eval,
                        'cost_usd': 0.0,
                        'provider': 'ollama',
                        'model': self.model,
                    }
                else:
                    return {'content': '', 'error': f'Ollama status {resp.status_code}: {resp.text}'}
        except Exception as e:
            return {'content': '', 'error': str(e)}

    async def generate_stream(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 1000
    ):
        """Stream token chunks from Ollama."""
        url = self.base_url.rstrip('/') + '/api/generate'
        payload = {
            'model': self.model,
            'system': system_prompt,
            'prompt': user_prompt,
            'options': {'temperature': temperature, 'num_predict': max_tokens},
            'stream': True,
        }
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                async with client.stream('POST', url, json=payload) as resp:
                    if resp.status_code != 200:
                        yield {'content': '', 'error': f'Stream error {resp.status_code}: {await resp.aread()}'}
                        return
                    async for line in resp.aiter_lines():
                        if not line:
                            continue
                        try:
                            data = json.loads(line)
                        except Exception:
                            continue
                        if 'response' in data:
                            yield {'content': data['response']}
        except Exception as e:
            yield {'content': '', 'error': str(e)}

class ProviderManager:
    _instance: Optional[LLMProvider] = None
    _provider_name: str = ''
    _api_key: str = ''
    _webhook_url: str = ''

    @classmethod
    def get_provider(cls) -> LLMProvider:
        if cls._instance is not None:
            return cls._instance
        provider_name = os.getenv('LLM_PROVIDER', 'groq').lower()
        if provider_name == 'groq':
            cls._instance = GroqProvider()
        elif provider_name == 'gemini':
            cls._instance = GeminiProvider()
        elif provider_name == 'openai':
            cls._instance = OpenAIProvider()
        elif provider_name == 'azure':
            cls._instance = AzureOpenAIProvider()
        elif provider_name == 'ollama':
            cls._instance = OllamaProvider()
        else:
            cls._instance = GroqProvider()
        cls._provider_name = provider_name
        return cls._instance

    @classmethod
    def get_provider_info(cls) -> Dict[str, Any]:
        provider = cls.get_provider()
        model_name = getattr(provider, 'model', getattr(provider, 'deployment', 'unknown'))
        return {
            'provider': cls._provider_name or os.getenv('LLM_PROVIDER', 'groq').lower(),
            'model': model_name
        }

    @classmethod
    def get_full_config(cls) -> Dict[str, Any]:
        """Return current provider configuration for the admin settings UI."""
        provider = cls.get_provider()
        provider_name = cls._provider_name or os.getenv('LLM_PROVIDER', 'groq').lower()
        model_name = getattr(provider, 'model', getattr(provider, 'deployment', 'unknown'))
        base_url = getattr(provider, 'base_url', '')
        has_api_key = bool(getattr(provider, 'api_key', ''))
        return {
            'provider': provider_name,
            'model': model_name,
            'ollama_base_url': base_url if provider_name == 'ollama' else os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11434'),
            'has_api_key': has_api_key,
            'escalation_webhook_url': cls._webhook_url,
        }

    @classmethod
    def reconfigure(cls, provider_name: str, model: str, api_key: str = '', ollama_base_url: str = '', escalation_webhook_url: str = '') -> Dict[str, Any]:
        """Hot-swap the LLM provider at runtime without restarting the server."""
        provider_name = provider_name.lower().strip()
        model = model.strip()

        if provider_name == 'groq':
            key = api_key or os.getenv('GROQ_API_KEY', '')
            if not key:
                return {'success': False, 'error': 'Groq API key is required. Please paste your gsk_... key or set GROQ_API_KEY in .env'}
            cls._instance = GroqProvider(api_key=key, model=model or 'llama-3.3-70b-versatile')
            cls._api_key = key
            os.environ['GROQ_API_KEY'] = key
            os.environ['GROQ_MODEL'] = model or 'llama-3.3-70b-versatile'

        elif provider_name == 'openai':
            key = api_key or os.getenv('OPENAI_API_KEY', '')
            if not key:
                return {'success': False, 'error': 'OpenAI API key is required. Please paste your sk-... key.'}
            cls._instance = OpenAIProvider(api_key=key, model=model or 'gpt-4o-mini')
            cls._api_key = key
            os.environ['OPENAI_API_KEY'] = key
            os.environ['OPENAI_MODEL'] = model or 'gpt-4o-mini'

        elif provider_name == 'gemini':
            key = api_key or os.getenv('GEMINI_API_KEY', '')
            if not key:
                return {'success': False, 'error': 'Gemini API key is required. Please paste your AIza... key or set GEMINI_API_KEY in .env'}
            cls._instance = GeminiProvider(api_key=key, model=model or 'gemini-1.5-flash')
            cls._api_key = key
            os.environ['GEMINI_API_KEY'] = key
            os.environ['GEMINI_MODEL'] = model or 'gemini-1.5-flash'

        elif provider_name == 'ollama':
            base_url = ollama_base_url or os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11434')
            cls._instance = OllamaProvider(base_url=base_url, model=model or 'qwen2.5:1.5b')
            cls._api_key = ''
            os.environ['OLLAMA_BASE_URL'] = base_url
            os.environ['OLLAMA_MODEL'] = model or 'qwen2.5:1.5b'

        else:
            return {'success': False, 'error': f'Unknown provider: {provider_name}. Supported: groq, openai, gemini, ollama'}

        cls._provider_name = provider_name
        cls._webhook_url = escalation_webhook_url or cls._webhook_url
        os.environ['LLM_PROVIDER'] = provider_name
        config = cls.get_full_config()
        config['success'] = True
        return config

    @classmethod
    def set_provider(cls, provider: LLMProvider):
        cls._instance = provider