"""Discovery and configuration access for an Omarchy Quattro installation."""

import json
import os
import shutil
import subprocess
import tempfile
from copy import deepcopy
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class OmarchyError(RuntimeError):
    pass


@dataclass(frozen=True)
class OmarchyPaths:
    root: Path
    user_config: Path

    @property
    def shell_config(self) -> Path:
        return self.user_config / "omarchy" / "shell.json"

    @property
    def hypr_config(self) -> Path:
        return self.user_config / "hypr"

    @property
    def shell_plugins(self) -> Path:
        return self.root / "shell" / "plugins"


@dataclass(frozen=True)
class ShellConfig:
    version: int
    bar: dict[str, Any]
    idle: dict[str, Any]
    plugins: list[Any]
    extra: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            **deepcopy(self.extra),
            "version": self.version,
            "idle": deepcopy(self.idle),
            "bar": deepcopy(self.bar),
            "plugins": deepcopy(self.plugins),
        }


def discover_paths(env: dict[str, str] | None = None) -> OmarchyPaths:
    values = os.environ if env is None else env
    root = Path(values.get("OMARCHY_PATH", "/usr/share/omarchy")).expanduser()
    config_home = Path(values.get("XDG_CONFIG_HOME", Path.home() / ".config")).expanduser()
    return OmarchyPaths(root=root, user_config=config_home)


def installed(paths: OmarchyPaths | None = None) -> bool:
    current = paths or discover_paths()
    return (current.root / "bin").is_dir() and (current.root / "shell").is_dir()


def version() -> str:
    try:
        result = subprocess.run(
            ["omarchy", "version"],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (FileNotFoundError, subprocess.SubprocessError) as error:
        raise OmarchyError("Could not determine the installed Omarchy version") from error
    value = result.stdout.strip()
    if not value:
        raise OmarchyError("The Omarchy version command returned no version")
    return value


def load_shell_config(path: Path | None = None) -> ShellConfig:
    config_path = path or discover_paths().shell_config
    try:
        raw = json.loads(config_path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise OmarchyError(f"Could not read shell configuration: {config_path}") from error

    if not isinstance(raw, dict):
        raise OmarchyError("Shell configuration must contain a JSON object")
    version_value = raw.get("version", 1)
    bar = raw.get("bar", {})
    idle = raw.get("idle", {})
    plugins = raw.get("plugins", [])
    if not isinstance(version_value, int):
        raise OmarchyError("Shell configuration version must be an integer")
    if not isinstance(bar, dict) or not isinstance(idle, dict) or not isinstance(plugins, list):
        raise OmarchyError("Shell configuration has invalid bar, idle, or plugins data")
    extra = {
        key: deepcopy(value)
        for key, value in raw.items()
        if key not in {"version", "bar", "idle", "plugins"}
    }
    return ShellConfig(
        version=version_value,
        bar=deepcopy(bar),
        idle=deepcopy(idle),
        plugins=deepcopy(plugins),
        extra=extra,
    )


def validate_shell_config(config: ShellConfig) -> None:
    position = config.bar.get("position", "top")
    if position not in {"top", "bottom", "left", "right"}:
        raise OmarchyError(f"Unsupported bar position: {position}")
    transparent = config.bar.get("transparent", False)
    if not isinstance(transparent, bool):
        raise OmarchyError("Bar transparency must be true or false")
    for key in ("screensaver", "lock"):
        value = config.idle.get(key)
        invalid = value is not None and (
            not isinstance(value, int) or isinstance(value, bool) or value < 0
        )
        if invalid:
            raise OmarchyError(f"Idle {key} must be a non-negative whole number")
    layout = config.bar.get("layout", {})
    if not isinstance(layout, dict):
        raise OmarchyError("Bar layout must be an object")
    all_ids: list[str] = []
    for section in ("left", "center", "right"):
        widgets = layout.get(section, [])
        if not isinstance(widgets, list):
            raise OmarchyError(f"Bar {section} section must be a list")
        ids: list[str] = []
        for widget in widgets:
            if not isinstance(widget, dict) or not isinstance(widget.get("id"), str):
                raise OmarchyError(f"Every {section} bar widget must have an id")
            ids.append(widget["id"])
        if len(ids) != len(set(ids)):
            raise OmarchyError(f"Bar {section} section contains duplicate widgets")
        all_ids.extend(ids)
    if len(all_ids) != len(set(all_ids)):
        raise OmarchyError("A bar widget cannot appear in more than one section")


def widget_ids(config: ShellConfig, section: str) -> list[str]:
    layout = config.bar.get("layout", {})
    widgets = layout.get(section, []) if isinstance(layout, dict) else []
    return [widget["id"] for widget in widgets if isinstance(widget, dict) and "id" in widget]


def set_widget_ids(config: ShellConfig, section: str, ids: list[str]) -> None:
    layout = config.bar.setdefault("layout", {})
    if not isinstance(layout, dict):
        layout = {}
        config.bar["layout"] = layout
    existing: dict[str, dict[str, Any]] = {}
    for widgets in layout.values():
        if not isinstance(widgets, list):
            continue
        for widget in widgets:
            if isinstance(widget, dict) and isinstance(widget.get("id"), str):
                existing[widget["id"]] = widget
    layout[section] = [deepcopy(existing.get(plugin_id, {"id": plugin_id})) for plugin_id in ids]


def write_shell_config(config: ShellConfig, path: Path | None = None) -> Path:
    config_path = path or discover_paths().shell_config
    validate_shell_config(config)
    config_path.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S.%fZ")
    backup = config_path.with_name(f"{config_path.name}.bak.{stamp}")
    if config_path.exists():
        shutil.copy2(config_path, backup)

    rendered = json.dumps(config.to_dict(), indent=2, ensure_ascii=False) + "\n"
    temp_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=config_path.parent,
            prefix=f".{config_path.name}.",
            delete=False,
        ) as handle:
            handle.write(rendered)
            handle.flush()
            os.fsync(handle.fileno())
            temp_name = handle.name
        os.replace(temp_name, config_path)
        load_shell_config(config_path)
    except Exception:
        if temp_name is not None:
            Path(temp_name).unlink(missing_ok=True)
        if backup.exists():
            shutil.copy2(backup, config_path)
        raise
    return backup


def builtin_plugin_ids(paths: OmarchyPaths | None = None) -> list[str]:
    current = paths or discover_paths()
    plugin_ids: list[str] = []
    for manifest_path in current.shell_plugins.rglob("*manifest.json"):
        try:
            manifest = json.loads(manifest_path.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        plugin_id = manifest.get("id") if isinstance(manifest, dict) else None
        if isinstance(plugin_id, str):
            plugin_ids.append(plugin_id)
    return sorted(plugin_ids)


def builtin_bar_widget_ids(paths: OmarchyPaths | None = None) -> list[str]:
    current = paths or discover_paths()
    ids: list[str] = []
    for manifest_path in current.shell_plugins.rglob("*manifest.json"):
        try:
            manifest = json.loads(manifest_path.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(manifest, dict) or "bar-widget" not in manifest.get("kinds", []):
            continue
        plugin_id = manifest.get("id")
        if isinstance(plugin_id, str):
            ids.append(plugin_id)
    return sorted(ids)
