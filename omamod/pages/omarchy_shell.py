"""Omarchy Shell configuration page."""

from copy import deepcopy

from gi.repository import Adw, Gtk

from omamod.core.omarchy import (
    OmarchyError,
    builtin_bar_widget_ids,
    load_shell_config,
    set_widget_ids,
    validate_shell_config,
    widget_ids,
    write_shell_config,
)
from omamod.core.pending import PendingChange
from omamod.pages.section import SectionPage
from omamod.ui import make_page_layout
from omamod.ui.icons import OMARCHY_SHELL_ICON

POSITIONS = ["top", "bottom", "left", "right"]


class OmarchyShellPage(SectionPage):
    def __init__(self, window, on_dirty_changed=None, push_undo=None):
        super().__init__(window, on_dirty_changed, push_undo)
        self._saved = load_shell_config()
        self._current = deepcopy(self._saved)
        self._syncing = False

    def build(self, header: Adw.HeaderBar) -> Adw.ToolbarView:
        toolbar, _page_box, content, _scrolled = make_page_layout(header=header)

        bar_group = Adw.PreferencesGroup(
            title="Bar",
            description="Changes hot-reload through Omarchy Shell when saved.",
        )
        self._position = Adw.ComboRow(title="Position", model=Gtk.StringList.new(POSITIONS))
        self._position.connect("notify::selected", self._on_position)
        bar_group.add(self._position)

        self._transparent = Adw.SwitchRow(title="Transparent background")
        self._transparent.connect("notify::active", self._on_transparent)
        bar_group.add(self._transparent)

        self._anchor = Adw.EntryRow(title="Center anchor widget")
        self._anchor.connect("changed", self._on_anchor)
        bar_group.add(self._anchor)
        content.append(bar_group)

        layout_group = Adw.PreferencesGroup(
            title="Widget layout",
            description=self._layout_description(),
        )
        self._layout_rows: dict[str, Adw.EntryRow] = {}
        for section in ("left", "center", "right"):
            row = Adw.EntryRow(title=section.title())
            row.connect("changed", self._on_layout, section)
            layout_group.add(row)
            self._layout_rows[section] = row
        content.append(layout_group)

        idle_group = Adw.PreferencesGroup(
            title="Idle",
            description="Seconds of inactivity. Set 0 to disable a stage.",
        )
        self._screensaver = Adw.SpinRow.new_with_range(0, 86400, 30)
        self._screensaver.set_title("Screensaver after")
        self._screensaver.connect("notify::value", self._on_idle, "screensaver")
        idle_group.add(self._screensaver)

        self._lock = Adw.SpinRow.new_with_range(0, 86400, 30)
        self._lock.set_title("Lock after")
        self._lock.connect("notify::value", self._on_idle, "lock")
        idle_group.add(self._lock)
        content.append(idle_group)

        self._sync_widgets()
        return toolbar

    def is_dirty(self) -> bool:
        return self._current != self._saved

    def save(self) -> None:
        validate_shell_config(self._current)
        write_shell_config(self._current)
        self.mark_saved()

    def mark_saved(self) -> None:
        self._saved = deepcopy(self._current)
        self._notify_dirty()

    def discard(self) -> None:
        self._current = deepcopy(self._saved)
        self._sync_widgets()
        self._notify_dirty()

    def iter_pending_changes(self):
        if not self.is_dirty():
            return ()
        return (
            PendingChange(
                category="Omarchy Shell",
                title="Shell configuration",
                subtitle="Bar, widget layout, or idle settings changed",
                revert=self.discard,
                navigate_to="omarchy_shell",
                icon=OMARCHY_SHELL_ICON,
            ),
        )

    def pending_change_count(self) -> int:
        return int(self.is_dirty())

    def _changed(self) -> None:
        if self._syncing:
            return
        self._notify_dirty()

    @staticmethod
    def _layout_description() -> str:
        available = ", ".join(builtin_bar_widget_ids())
        prefix = "Comma-separated plugin IDs. Their order is the rendered order."
        return f"{prefix} Available: {available}" if available else prefix

    def _sync_widgets(self) -> None:
        if not hasattr(self, "_position"):
            return
        self._syncing = True
        try:
            position = self._current.bar.get("position", "top")
            self._position.set_selected(POSITIONS.index(position) if position in POSITIONS else 0)
            self._transparent.set_active(bool(self._current.bar.get("transparent", False)))
            self._anchor.set_text(str(self._current.bar.get("centerAnchor", "")))
            for section, row in self._layout_rows.items():
                row.set_text(", ".join(widget_ids(self._current, section)))
            self._screensaver.set_value(int(self._current.idle.get("screensaver", 0)))
            self._lock.set_value(int(self._current.idle.get("lock", 0)))
        finally:
            self._syncing = False

    def _on_position(self, row, _pspec) -> None:
        if self._syncing:
            return
        self._current.bar["position"] = POSITIONS[row.get_selected()]
        self._changed()

    def _on_transparent(self, row, _pspec) -> None:
        if self._syncing:
            return
        self._current.bar["transparent"] = row.get_active()
        self._changed()

    def _on_anchor(self, row) -> None:
        if self._syncing:
            return
        self._current.bar["centerAnchor"] = row.get_text().strip()
        self._changed()

    def _on_layout(self, row, section: str) -> None:
        if self._syncing:
            return
        ids = [value.strip() for value in row.get_text().split(",") if value.strip()]
        set_widget_ids(self._current, section, ids)
        self._changed()

    def _on_idle(self, row, _pspec, key: str) -> None:
        if self._syncing:
            return
        self._current.idle[key] = int(row.get_value())
        self._changed()

    def validate(self) -> str | None:
        try:
            validate_shell_config(self._current)
        except OmarchyError as error:
            return str(error)
        return None
