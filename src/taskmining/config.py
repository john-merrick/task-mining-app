from __future__ import annotations

import json
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    db_path: str = "data/taskmining.db"
    screenshot_dir: str = "data/screenshots"
    screenshot_interval_sec: int = 30
    gap_threshold_sec: int = 90
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    embedding_model: str = "all-MiniLM-L6-v2"
    anonymise_keystrokes: bool = True
    blocked_apps: list[str] = []
    retention_days: int = 90
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    pid_file: str = "data/recorder.pid"

    @field_validator("blocked_apps", mode="before")
    @classmethod
    def parse_blocked_apps(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str):
            try:
                return json.loads(v)
            except (json.JSONDecodeError, TypeError):
                return [a.strip() for a in v.split(",") if a.strip()]
        return v

    @property
    def db_url(self) -> str:
        return f"sqlite:///{self.resolved_db_path}"

    @property
    def resolved_db_path(self) -> Path:
        return Path(self.db_path).resolve()

    @property
    def resolved_screenshot_dir(self) -> Path:
        return Path(self.screenshot_dir).resolve()

    @property
    def resolved_pid_file(self) -> Path:
        return Path(self.pid_file).resolve()


settings = Settings()
