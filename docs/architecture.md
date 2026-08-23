# OmaMod architecture

## Product boundary

OmaMod owns graphical configuration for Hyprland through Quattro's Lua overrides and
for Omarchy Shell through `shell.json`, Quickshell manifests, and supported `omarchy`
commands. It is not a package manager or a replacement implementation of Omarchy's
CLI.

## Data sources

| Source | Role | Access |
| --- | --- | --- |
| `/usr/share/omarchy/default/hypr` | Hyprland defaults and Lua helpers | read-only |
| `/usr/share/omarchy/config/omarchy/shell.json` | shell defaults | read-only |
| `/usr/share/omarchy/shell/plugins/*/manifest.json` | built-in plugin schema | read-only |
| `~/.config/hypr/*.lua` | user Hyprland overrides | read/write |
| `~/.config/omarchy/shell.json` | shell layout, idle, and plugins | read/write |
| `~/.config/omarchy/plugins` | cloned/user Quickshell plugins | read/write |
| `~/.config/omarchy/themes` | custom themes | read/write |

Roots are discovered through `OMARCHY_PATH`, `XDG_CONFIG_HOME`, and the Omarchy CLI
instead of assuming a username.

## Milestones

1. Quattro foundation: preserve the Hyprland editor, detect Omarchy, model shell
   configuration and manifests, then add atomic writes, backups, and validation.
2. Shell control center: bar layout and widget settings, idle timing, plugin browsing,
   clone/remove workflows, live reload, and visible errors.
3. Omarchy-native Hyprland: map controls to Quattro's individual Lua override files,
   distinguish packaged defaults from overrides, and validate every save.
4. Desktop appearance: themes, previews, colors, fonts, backgrounds, extensions,
   branding, and hooks.
5. Profiles and recovery: combined Hyprland/shell profiles, cross-file diffs, backup
   history, rollback, sharing, and version compatibility reports.

## Write transaction

Every mutation follows one transaction: parse current state, validate the proposal,
render to a temporary sibling, create a timestamped backup, atomically replace the
target, run the component validator, and roll back if validation fails. Live IPC
preview remains separate from persistence so closing OmaMod can discard a preview.
