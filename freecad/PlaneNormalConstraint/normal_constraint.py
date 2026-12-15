"""Drive Draft's plane-normal and global-Z constraints from outside Draft.

Everything here talks to the two objects Draft publishes on ``FreeCADGui``:

* ``draftToolBar`` - the live Draft/BIM task panel. Its ``constrain("x"|"y"|"z")``
  method is what Draft's own in-command X, Y and Z key shortcuts call.
* ``Snapper`` - the cursor snapper. Its ``mask`` selects the constraint: the axis
  names ``"x"``, ``"y"`` and ``"z"`` mean the working plane axes, where ``"z"``
  is ``wp.axis``, the working plane normal. A direction vector is accepted too,
  and constrains along that vector; Draft uses the same mechanism when you lock
  the current angle.

So there are two constraints:

* :data:`MODE_PLANE_NORMAL` - Draft's own ``"z"`` mask, along the working plane
  normal. A segment drawn with it is perpendicular to the working plane.
* :data:`MODE_GLOBAL_Z` - the direction vector ``(0, 0, 1)``, so a segment drawn
  with it is parallel to the global Z axis, whatever the working plane is.

Draft keeps the constraint state in two places: the task panel's ``mask`` (which
also drives which input fields stay editable) and the snapper's ``mask`` (which
drives the 3D cursor). Draft clears its panel mask on its own at times - when a
command ends, or when the length/angle field gets locked - while the snapper can
still be masked. So the state is read from both, and clearing always clears both.

The constraint is applied by :func:`hold` / :func:`release_hold`: it lasts only
for as long as a key chord is physically held, and the constraint that was active
before the chord went down is put back afterwards. So the keys behave like
modifiers and never leave the tool stuck.

Nothing is monkey-patched and no FreeCAD module is imported here, so the logic
can be exercised without a running FreeCAD.
"""

#: Draft's identifier for the working plane normal (``WorkingPlane.PlaneBase.axis``).
AXIS = "z"

#: The axis names Draft's constraint understands.
AXES = ("x", "y", "z")

#: Hold the next point on the working plane normal (perpendicular to the plane).
MODE_PLANE_NORMAL = "plane_normal"

#: Hold the next point on the global Z axis (parallel to the global Z axis).
MODE_GLOBAL_Z = "global_z"

#: Sentinel for the mask that was active before the hotkey chord went down.
_UNSET = object()
_hold_previous = _UNSET


def panel(gui):
    """Draft's live task panel, or ``None`` when Draft is not loaded."""
    return getattr(gui, "draftToolBar", None)


def snapper(gui):
    """Draft's cursor snapper, or ``None`` when Draft is not loaded."""
    return getattr(gui, "Snapper", None)


def drawing_active(gui):
    """True while a Draft or BIM tool owns the task panel.

    ``gui_base_original.Creator`` sets ``sourceCmd`` when a tool starts and
    clears it when the tool finishes.
    """
    tool_panel = panel(gui)
    return tool_panel is not None and getattr(tool_panel, "sourceCmd", None) is not None


def _panel_mask(gui):
    return getattr(panel(gui), "mask", None)


def _snapper_mask(gui):
    return getattr(snapper(gui), "mask", None)


def _axis_name(mask):
    """*mask* as an axis name, or ``None`` when it is not one.

    The mask can also be a direction vector, so the check is explicit.
    """
    if isinstance(mask, str) and mask in AXES:
        return mask
    return None


def _same_direction(mask, direction):
    """True when *mask* is a direction vector equal to *direction*."""
    try:
        return abs((mask - direction).Length) < 1e-9
    except Exception:
        return False


def current_mask(gui):
    """The constraint Draft is using: an axis name, a direction vector, or None."""
    axis = _axis_name(_panel_mask(gui))
    if axis is not None:
        return axis
    return _snapper_mask(gui)


def current_axis(gui):
    """The axis name Draft is constrained to, or ``None`` for a vector or no mask."""
    return _axis_name(current_mask(gui))


def is_constrained(gui):
    """Is the cursor locked to the working plane normal?"""
    return current_axis(gui) == AXIS


def is_global_z(gui, direction):
    """Is the cursor locked to *direction* by a snapper mask?"""
    return _panel_mask(gui) is None and _same_direction(_snapper_mask(gui), direction)


def _set_axis(gui, axis):
    """Force both halves of Draft's state to *axis*; True when it is set."""
    tool_panel = panel(gui)
    cursor = snapper(gui)

    if _panel_mask(gui) == axis and _snapper_mask(gui) == axis:
        return True

    switch = getattr(tool_panel, "constrain", None)
    if callable(switch) and _panel_mask(gui) != axis:
        # Draft's own switch: sets both masks and updates the live preview point.
        switch(axis)
        if _panel_mask(gui) == axis and _snapper_mask(gui) == axis:
            return True

    # Fallback for panels without a usable toggler, or a stale half of the state.
    if hasattr(cursor, "mask"):
        cursor.mask = axis
    if hasattr(tool_panel, "mask"):
        tool_panel.mask = axis
    return _panel_mask(gui) == axis


def _set_vector(gui, direction):
    """Constrain along *direction*; True when the snapper took the vector.

    Draft's panel switch only knows ``x``, ``y`` and ``z``, so the panel half is
    cleared and the direction goes straight to the snapper, which is the same
    state Draft leaves behind when you lock the current angle.
    """
    tool_panel = panel(gui)
    cursor = snapper(gui)

    if direction is None or cursor is None or not hasattr(cursor, "mask"):
        return False
    if is_global_z(gui, direction):
        return True

    if tool_panel is not None and _axis_name(_panel_mask(gui)) is not None:
        tool_panel.mask = None
    cursor.mask = direction
    return _same_direction(_snapper_mask(gui), direction)


def _clear(gui):
    """Drop the constraint whichever half of Draft's state still has it.

    Returns whether a constraint is still on afterwards.
    """
    tool_panel = panel(gui)
    cursor = snapper(gui)

    mask = _panel_mask(gui)
    switch = getattr(tool_panel, "constrain", None)
    if _axis_name(mask) is not None and callable(switch):
        # Draft's own switch, so it also re-enables the X/Y/length fields.
        switch(mask)
        if _panel_mask(gui) is None and _snapper_mask(gui) is None:
            return False

    # The panel may already have cleared its own mask while the snapper kept
    # ours, so clear both explicitly and drop the leftover constraint line.
    if tool_panel is not None and hasattr(tool_panel, "mask"):
        tool_panel.mask = None
    if cursor is not None:
        if hasattr(cursor, "mask"):
            cursor.mask = None
        unconstrain = getattr(cursor, "unconstrain", None)
        if callable(unconstrain):
            unconstrain()
    return current_mask(gui) is not None


def _apply(gui, mask):
    """Put Draft back into the constraint state *mask*; True when it is applied."""
    axis = _axis_name(mask)
    if axis is not None:
        _set_axis(gui, axis)
        return current_axis(gui) == axis
    if mask is None:
        return not _clear(gui)
    return _set_vector(gui, mask)


def _forget_hold():
    global _hold_previous
    _hold_previous = _UNSET


def hold(gui, mode=MODE_PLANE_NORMAL, direction=None):
    """Constrain along *mode* while a key chord is held down.

    *direction* is the vector for :data:`MODE_GLOBAL_Z`; it comes from the
    caller, so this module needs no FreeCAD import.

    Remembers the constraint that was active before, so :func:`release_hold` can
    put it back. Returns whether the constraint is on, or ``None`` when there is
    nothing to constrain (Draft not loaded, or no drawing tool running).
    """
    global _hold_previous

    if panel(gui) is None or not drawing_active(gui):
        _forget_hold()
        return None

    if _hold_previous is _UNSET:
        _hold_previous = current_mask(gui)

    if mode == MODE_GLOBAL_Z:
        if _set_vector(gui, direction):
            return True
        # The snapper would not take a direction: keep the plane normal, so the
        # key still does something useful.
        mode = MODE_PLANE_NORMAL

    if current_axis(gui) == AXIS:
        return True

    _set_axis(gui, AXIS)
    return is_constrained(gui)


def release_hold(gui):
    """Undo :func:`hold`, restoring the constraint that was active before it.

    Returns whether any constraint is on afterwards, or ``None`` when no hold was
    active.
    """
    global _hold_previous

    if _hold_previous is _UNSET:
        return None

    previous = _hold_previous
    _hold_previous = _UNSET

    if panel(gui) is None or not drawing_active(gui):
        # The tool finished while the chord was down; Draft already reset itself.
        return None

    _apply(gui, previous)
    return current_mask(gui) is not None
