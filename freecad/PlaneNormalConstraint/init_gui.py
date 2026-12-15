"""Install the Shift+P and Shift+Z hotkeys when the FreeCAD GUI starts.

FreeCAD imports this file once at GUI start. The addon has no workbench: the keys
are an application-wide key filter, so they work in Draft, in BIM and anywhere
else that uses Draft's task panel. Nothing is added to the workbench selector,
the toolbars or the menus.
"""

import FreeCAD

try:
    from .hotkey import install as _install_hotkey
except Exception as _error:  # never stop FreeCAD from starting
    FreeCAD.Console.PrintError(
        "Plane Normal: the addon could not be loaded: {}\n".format(_error)
    )
else:
    if _install_hotkey() is None:
        FreeCAD.Console.PrintWarning(
            "Plane Normal: the hotkeys are not available yet (no Qt application).\n"
        )
