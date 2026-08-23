"""Widget factory — creates the right Adw widget for each schema option type.

Each widget row gets:
- A modified-from-default visual indicator (accent left border)
- A reset-to-default button that appears on hover
- Error shake/flash on IPC failure
- Scale pulse on reset

The package is split by widget family (``base``, ``numeric``, ``text``,
``color``, ``combo``, ``multi``, ``factory``); this module re-exports the
public surface so existing ``from omamod.ui.options import …`` imports
keep working.
"""

from omamod.ui.options.base import OptionRow, digits_for_step
from omamod.ui.options.factory import create_option_row
from omamod.ui.options.keyboard import KeyboardLayoutsOptionRow

__all__ = ["KeyboardLayoutsOptionRow", "OptionRow", "create_option_row", "digits_for_step"]
