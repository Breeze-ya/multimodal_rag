import re
from pathlib import Path

import config_data as config
from file_history_store import FileChatMessageHistory


SESSION_ID_PATTERN = re.compile(r"[^0-9A-Za-z_\-\u4e00-\u9fff]+")


def normalize_session_id(session_id: str) -> str:
    cleaned = SESSION_ID_PATTERN.sub("_", session_id.strip())
    cleaned = cleaned.strip("_")
    return cleaned or config.default_session_id


def get_history_dir() -> Path:
    history_dir = Path(config.chat_history_directory)
    history_dir.mkdir(parents=True, exist_ok=True)
    return history_dir


def list_sessions() -> list[str]:
    history_dir = get_history_dir()
    sessions = sorted(path.name for path in history_dir.iterdir() if path.is_file())
    if not sessions:
        create_session(config.default_session_id)
        sessions = [config.default_session_id]
    return sessions


def create_session(session_id: str) -> str:
    normalized_session_id = normalize_session_id(session_id)
    history = FileChatMessageHistory(normalized_session_id, config.chat_history_directory)
    if not Path(history.file_path).exists():
        history.clear()
    return normalized_session_id


def clear_session(session_id: str):
    FileChatMessageHistory(session_id, config.chat_history_directory).clear()


def get_session_messages(session_id: str):
    return FileChatMessageHistory(session_id, config.chat_history_directory).messages


def build_session_config(session_id: str) -> dict:
    return {
        "configurable": {
            "session_id": session_id,
        }
    }
