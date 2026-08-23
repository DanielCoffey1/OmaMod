import json
from pathlib import Path

import pytest

from omamod.core.omarchy import (
    OmarchyError,
    OmarchyPaths,
    ShellConfig,
    builtin_plugin_ids,
    discover_paths,
    installed,
    load_shell_config,
    set_widget_ids,
    validate_shell_config,
    widget_ids,
    write_shell_config,
)


class TestDiscovery:
    def test_uses_environment_paths(self, tmp_path: Path):
        paths = discover_paths(
            {"OMARCHY_PATH": str(tmp_path / "share"), "XDG_CONFIG_HOME": str(tmp_path / "cfg")}
        )

        assert paths.root == tmp_path / "share"
        assert paths.shell_config == tmp_path / "cfg" / "omarchy" / "shell.json"
        assert paths.hypr_config == tmp_path / "cfg" / "hypr"

    def test_detects_quattro_layout(self, tmp_path: Path):
        (tmp_path / "bin").mkdir()
        (tmp_path / "shell").mkdir()

        assert installed(OmarchyPaths(tmp_path, tmp_path / "config"))


class TestShellConfig:
    def test_loads_supported_sections(self, tmp_path: Path):
        config_path = tmp_path / "shell.json"
        config_path.write_text(
            json.dumps(
                {
                    "version": 1,
                    "bar": {"position": "top"},
                    "idle": {"lock": 300},
                    "plugins": ["local.example"],
                }
            )
        )

        config = load_shell_config(config_path)

        assert config.version == 1
        assert config.bar["position"] == "top"
        assert config.idle["lock"] == 300
        assert config.plugins == ["local.example"]

    def test_preserves_unknown_top_level_data(self, tmp_path: Path):
        config_path = tmp_path / "shell.json"
        config_path.write_text('{"version": 1, "future": {"enabled": true}}')

        config = load_shell_config(config_path)

        assert config.to_dict()["future"] == {"enabled": True}

    def test_rejects_invalid_shape(self, tmp_path: Path):
        config_path = tmp_path / "shell.json"
        config_path.write_text('{"bar": []}')

        with pytest.raises(OmarchyError, match="invalid bar"):
            load_shell_config(config_path)


class TestPlugins:
    def test_reads_ids_and_skips_broken_manifests(self, tmp_path: Path):
        plugins = tmp_path / "shell" / "plugins"
        (plugins / "clock").mkdir(parents=True)
        (plugins / "clock" / "manifest.json").write_text('{"id": "omarchy.clock"}')
        (plugins / "broken").mkdir()
        (plugins / "broken" / "manifest.json").write_text("not-json")

        assert builtin_plugin_ids(OmarchyPaths(tmp_path, tmp_path / "config")) == ["omarchy.clock"]


class TestWidgetLayout:
    def test_reorders_without_losing_widget_settings(self):
        config = ShellConfig(
            version=1,
            bar={
                "layout": {
                    "left": [{"id": "omarchy.clock", "format": "HH:mm"}],
                    "right": [{"id": "omarchy.power"}],
                }
            },
            idle={},
            plugins=[],
            extra={},
        )

        set_widget_ids(config, "left", ["omarchy.power", "omarchy.clock"])

        assert widget_ids(config, "left") == ["omarchy.power", "omarchy.clock"]
        assert config.bar["layout"]["left"][1]["format"] == "HH:mm"

    def test_rejects_widget_in_two_sections(self):
        config = ShellConfig(
            version=1,
            bar={
                "layout": {
                    "left": [{"id": "omarchy.clock"}],
                    "right": [{"id": "omarchy.clock"}],
                }
            },
            idle={},
            plugins=[],
            extra={},
        )

        with pytest.raises(OmarchyError, match="more than one section"):
            validate_shell_config(config)


class TestWriteShellConfig:
    def test_writes_atomically_and_creates_backup(self, tmp_path: Path):
        path = tmp_path / "shell.json"
        path.write_text('{"version": 1, "old": true}\n')
        config = ShellConfig(
            version=1,
            bar={"position": "bottom", "transparent": True, "layout": {}},
            idle={"screensaver": 120, "lock": 300},
            plugins=[],
            extra={"future": 42},
        )

        backup = write_shell_config(config, path)

        assert json.loads(backup.read_text()) == {"version": 1, "old": True}
        assert json.loads(path.read_text())["future"] == 42
        assert load_shell_config(path).bar["position"] == "bottom"

    def test_invalid_config_does_not_touch_file(self, tmp_path: Path):
        path = tmp_path / "shell.json"
        original = '{"version": 1}\n'
        path.write_text(original)
        config = ShellConfig(
            version=1,
            bar={"position": "ceiling"},
            idle={},
            plugins=[],
            extra={},
        )

        with pytest.raises(OmarchyError, match="Unsupported"):
            write_shell_config(config, path)

        assert path.read_text() == original
        assert list(tmp_path.glob("*.bak.*")) == []
