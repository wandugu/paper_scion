"""通用工具函数，供仓库内多个脚本复用。"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict

import yaml

SRC_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = SRC_DIR.parent
LANGUAGE_SUFFIXES = ("_zh", "_en")
_ENV_VAR_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-(.*?))?\}")


def expand_env_vars(value: Any) -> Any:
    """Expand ${VAR} and ${VAR:-default} in config values recursively."""
    if isinstance(value, dict):
        return {key: expand_env_vars(item) for key, item in value.items()}
    if isinstance(value, list):
        return [expand_env_vars(item) for item in value]
    if not isinstance(value, str):
        return value

    def replace(match: re.Match[str]) -> str:
        name, default = match.groups()
        if name in os.environ:
            return os.environ[name]
        return default if default is not None else match.group(0)

    return _ENV_VAR_PATTERN.sub(replace, value)


def resolve_project_path(path_str: str | Path) -> Path:
    """将任意路径解析为相对于仓库根目录的绝对路径。"""

    path = Path(path_str).expanduser()
    if path.is_absolute():
        return path
    return (PROJECT_ROOT / path).resolve()


def load_yaml_config(path: Path | None = None) -> Dict[str, Any]:
    """加载 YAML 配置文件并返回字典。"""

    config_path = Path(path) if path else PROJECT_ROOT / "config" / "config.yaml"
    if not config_path.exists():
        raise FileNotFoundError(f"未找到配置文件: {config_path}")
    with config_path.open("r", encoding="utf-8") as fp:
        data = expand_env_vars(yaml.safe_load(fp) or {})
    if not isinstance(data, dict):
        raise ValueError("配置文件内容必须是 JSON/YAML 字典结构。")
    return data


def save_json(path: Path, payload: Any) -> None:
    """以 UTF-8 编码写入 JSON，并自动创建父目录。"""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def append_language_suffix(name: str, language: str) -> str:
    """在名称末尾追加语言后缀（_zh 或 _en），已存在时保持不变。"""

    if not name:
        return name
    normalized = name.strip()
    lower_name = normalized.lower()
    for suffix in LANGUAGE_SUFFIXES:
        if lower_name.endswith(suffix):
            return normalized
    suffix = f"_{language.lower()}"
    if lower_name.endswith(suffix):
        return normalized
    return f"{normalized}{suffix}"


def apply_language_suffix(path: Path, language: str) -> Path:
    """确保文件名包含语言后缀。"""

    if not path.name:
        return path
    stem = append_language_suffix(path.stem, language)
    return path.with_name(f"{stem}{path.suffix}")


__all__ = [
    "LANGUAGE_SUFFIXES",
    "PROJECT_ROOT",
    "SRC_DIR",
    "append_language_suffix",
    "apply_language_suffix",
    "expand_env_vars",
    "load_yaml_config",
    "resolve_project_path",
    "save_json",
]
