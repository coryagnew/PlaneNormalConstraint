"""Application-wide, momentary Shift+P and Shift+Z constraints.

Shift+P holds the next point on the working plane normal, so the next segment is
perpendicular to the working plane. Shift+Z holds it on the global Z axis, so the
next segment is parallel to the global Z axis, even when the working plane is
tilted.

Both chords behave like modifiers, not switches: the constraint is applied the
moment the chord goes down and is removed as soon as it comes up, putting back
any X, Y or Z constraint that was active before. Nothing is left sticky, so the
polyline returns to unconstrained drawing when the keys are let go.

The filter is installed on the ``QApplication`` so the chords are seen no matter
which widget has focus: the 3D view, or one of Draft's task-panel fields. It only
swallows a key while a Draft/BIM tool is running, so the keys keep their normal
meaning everywhere else (and Ctrl+Shift+Z, Alt+Shift+Z and friends are never
touched).
"""

from __future__ import annotations

import traceback

import FreeCAD
import FreeCADGui

try:  # FreeCAD ships PySide (Qt 5 era) or the PySide6 mapping under this name
    import PySide.QtCore as QtCore
    import PySide.QtWidgets as QtWidgets
except ImportError:  # pragma: no cover - only on unusual builds
    QtCore = None
    QtWidgets = None

from . import normal_constraint

_IGNORED_MODIFIERS = (
    QtCore.Qt.ControlModifier | QtCore.Qt.AltModifier | QtCore.Qt.MetaModifier
    if QtCore is not None
    else 0
)

CHORD_KEYS = ("P", "Z")

_filter = None


def _mode_for(key):
    """The constraint a chord letter selects, or ``None`` for other keys."""
    if QtCore is None:
        return None
    if key == QtCore.Qt.Key_P:
        return normal_constraint.MODE_PLANE_NORMAL
    if key == QtCore.Qt.Key_Z:
        return normal_constraint.MODE_GLOBAL_Z
    return None


def _is_chord_key(key):
    return _mode_for(key) is not None


def _direction(mode):
    """The constraint vector for *mode*, or ``None`` for the panel's own axes."""
    if mode != normal_constraint.MODE_GLOBAL_Z:
        return None
    return FreeCAD.Vector(0, 0, 1)


def chord_mode(event):
    """The mode for a fresh Shift+P or Shift+Z press, or ``None``.

    Autorepeat is not a press: the chord is already down, and the repeat must
    not re-apply the constraint.
    """
    if QtCore is None or event.type() != QtCore.QEvent.KeyPress:
        return None
    if event.isAutoRepeat():
        return None
    modifiers = event.modifiers()
    if modifiers & _IGNORED_MODIFIERS:
        return None
    if not (modifiers & QtCore.Qt.ShiftModifier):
        return None
    return _mode_for(event.key())


def _is_repeat(event):
    """True for the OS autorepeat presses of a held P or Z."""
    if QtCore is None or event.type() != QtCore.QEvent.KeyPress:
        return False
    return event.isAutoRepeat() and _is_chord_key(event.key())


def _is_release(event):
    """True when P, Z or Shift is let go (autorepeat releases do not count)."""
    if QtCore is None or event.type() != QtCore.QEvent.KeyRelease:
        return False
    if event.isAutoRepeat():
        return False
    return event.key() in (QtCore.Qt.Key_P, QtCore.Qt.Key_Z, QtCore.Qt.Key_Shift)


def _is_deactivation(event):
    """True when FreeCAD loses the keyboard focus while a chord is down."""
    if QtCore is None:
        return False
    return event.type() in (
        QtCore.QEvent.ApplicationDeactivate,
        QtCore.QEvent.WindowDeactivate,
    )


class ShiftChordFilter(QtCore.QObject if QtCore is not None else object):
    """Holds a plane-normal or global-Z constraint for as long as a chord is held."""

    def __init__(self):
        super().__init__()
        self._engaged = False
        self._down = None  # the chord letter key that is physically held

    def eventFilter(self, obj, event):  # noqa: N802 - Qt naming
        try:
            return self._filter_event(event)
        except Exception:
            FreeCAD.Console.PrintError(
                "Plane Normal: the constraint could not be applied:\n"
                + traceback.format_exc()
            )
            return False

    def _filter_event(self, event):
        if QtCore is None:
            return False

        if _is_deactivation(event):
            self._drop()
            return False

        mode = chord_mode(event)
        if mode is not None:
            self._down = event.key()
            if self._engaged:
                # The other chord went down first: swap the constraint over.
                self._engaged = False
                normal_constraint.release_hold(FreeCADGui)
            state = normal_constraint.hold(FreeCADGui, mode, _direction(mode))
            if state is None:
                # No Draft tool running: leave the key alone for everyone else.
                self._down = None
                return False

            self._engaged = True
            if not state:
                FreeCAD.Console.PrintWarning(
                    "Plane Normal: the {} constraint could not be applied.\n".format(
                        "Shift+Z" if mode == normal_constraint.MODE_GLOBAL_Z else "Shift+P"
                    )
                )
            return True

        if self._down is not None and _is_repeat(event):
            # While the chord is down (or after Shift was let go first, with the
            # letter still physically held) Draft must not read the repeats as
            # its own sticky shortcut.
            return True

        if _is_release(event):
            if event.key() == QtCore.Qt.Key_Shift:
                if self._engaged:
                    self._let_go()
            elif event.key() == self._down:
                self._down = None
                if self._engaged:
                    self._let_go()
            return False

        return False

    def _let_go(self):
        """Release the constraint but keep tracking a still-held key."""
        self._engaged = False
        normal_constraint.release_hold(FreeCADGui)

    def _drop(self):
        """Release the constraint and forget the physical key state."""
        self._down = None
        if self._engaged:
            self._engaged = False
            normal_constraint.release_hold(FreeCADGui)


def install(app=None):
    """Install the filter once and return it.

    Returns ``None`` when Qt is not available yet (for example during a console
    session), in which case FreeCAD simply runs without the chords.
    """
    global _filter
    if _filter is not None:
        return _filter
    if QtWidgets is None:
        return None

    application = app or QtWidgets.QApplication.instance()
    if application is None:
        return None

    _filter = ShiftChordFilter()
    application.installEventFilter(_filter)
    return _filter
