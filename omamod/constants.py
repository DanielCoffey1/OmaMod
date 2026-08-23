"""Application-wide constants shared across modules.

Pulling these into one module avoids hard-coded duplication across
``main``, ``window``, ``ui.about``, the window-rule self-target gate,
and the GSettings schema.
"""

# OmaMod's Flatpak-style application id. Must stay in sync with:
# - ``data/applications/app.omamod.OmaMod.desktop`` (Icon,
#   StartupWMClass, file basename).
# - ``data/metainfo/app.omamod.OmaMod.metainfo.xml``.
# - ``omamod/data/app.omamod.OmaMod.gschema.xml`` (schema id +
#   path-derived directory).
# It doubles as the GSettings schema id and the value Hyprland reports
# as ``class`` for our window (used by :func:`matches_omamod` to gate
# self-targeting window rules behind a confirmation dialog).
APPLICATION_ID: str = "app.omamod.OmaMod"
