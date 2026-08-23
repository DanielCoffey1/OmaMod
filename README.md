# OmaMod

OmaMod is a native GTK4/libadwaita control center for Omarchy Quattro. It brings
Hyprland and Omarchy Shell configuration together in one focused application, with
live previews, reviewable changes, safe persistence, and recovery tools.

## Highlights

- Native Omarchy Shell editor for bar position, transparency, center anchoring, and
  ordered left, center, and right widget layouts
- Quickshell plugin discovery using the manifests installed by Omarchy
- Screensaver and lock timing controls
- Live Hyprland configuration with undo and pending-change review
- Visual monitor layout editor with VRR, HDR, bit-depth, scale, and transform controls
- Keybind editor with interactive keyboard and mouse-button capture
- Window, layer, and workspace rule editors
- Animation and Bezier curve editors with live previews
- Autostart, environment variable, cursor, layout, and plugin configuration
- Named profiles with command-line switching
- Atomic Omarchy Shell saves with timestamped backups and rollback protection
- Preservation of unknown Quattro settings and widget-specific properties

## Requirements

- Omarchy Quattro
- Python 3.12 or newer
- GTK4, libadwaita, PyGObject, and pycairo
- A running Hyprland session for live previews

## Install

The installer uses `uv` or `pipx`, registers OmaMod in the application launcher, and
does not replace system Python packages.

```bash
curl -LsSf https://raw.githubusercontent.com/DanielCoffey1/OmaMod/main/install.sh | sh
```

Launch OmaMod from the application menu or run:

```bash
omamod
```

To uninstall:

```bash
curl -LsSf https://raw.githubusercontent.com/DanielCoffey1/OmaMod/main/install.sh | sh -s -- --uninstall
```

## Test from a checkout

```bash
git clone https://github.com/DanielCoffey1/OmaMod.git
cd OmaMod
uv sync
uv run omamod
```

Open **Omarchy → Shell**, make a small change such as toggling bar transparency,
review it through Pending Changes, and choose Save or Discard. Saving updates
`~/.config/omarchy/shell.json`; Omarchy Shell should hot-reload it immediately.

Timestamped backups are stored beside the configuration file:

```bash
ls -lt ~/.config/omarchy/shell.json*
```

If the shell does not visually refresh:

```bash
omarchy restart shell
```

## Development checks

```bash
uv run ruff check --fix omamod/ tests/
uv run ruff format omamod/ tests/
uv run pyright omamod/ tests/
uv run pytest tests/test_omarchy.py -v
uv build
```

## Safety

OmaMod treats `/usr/share/omarchy` as read-only. Packaged files are used only to
discover defaults, schemas, and plugin capabilities. User changes are restricted to
supported paths under `~/.config/hypr` and `~/.config/omarchy`.

Before replacing Omarchy Shell configuration, OmaMod validates the proposed data,
creates a timestamped backup, writes through a temporary sibling file, and atomically
replaces the target. Unknown settings are retained for forward compatibility.

## Project status

The Hyprland editor and initial Omarchy Shell editor are functional. Planned work
includes graphical drag-and-drop widget management, richer per-widget settings,
theme/background controls, user plugin management, hooks, and combined Omarchy
profiles. See [docs/architecture.md](docs/architecture.md).

## Author

Created and maintained by [Daniel Coffey](https://github.com/DanielCoffey1).

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
