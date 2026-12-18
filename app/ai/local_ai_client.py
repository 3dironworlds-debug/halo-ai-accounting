from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction
from dataclasses import dataclass
import requests
from app.config import AppSettings, load_settings

@dataclass
class AIResult:
    ok: bool
    text: str
    raw: str = ""

class LocalAIClient:
    def __init__(self, settings: AppSettings | None = None) -> None:
        self.settings = settings or load_settings()

    def ask(self, system_prompt: str, user_prompt: str) -> AIResult:
        if not self.settings.local_ai_enabled:
            return AIResult(False, tr('AI غیرفعال است.'))
        payload = {
            "model": self.settings.local_ai_model,
            "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
            "temperature": 0.15,
            "max_tokens": 1200,
        }
        try:
            response = requests.post(self.settings.local_ai_base_url, json=payload, timeout=self.settings.local_ai_timeout_seconds)
            response.raise_for_status()
            raw = response.text
            data = response.json()
            return AIResult(True, data["choices"][0]["message"]["content"].strip(), raw)
        except Exception as exc:
            return AIResult(False, ''.join([tr('اتصال به AI لوکال برقرار نشد: '), f'{exc}']), "")
