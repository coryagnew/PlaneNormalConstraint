"""Plane Normal Constraint: Shift+P and Shift+Z constraints for Draft and BIM.

The constraints themselves are Draft's own; this addon only makes them reachable
from global keys while a drawing tool is running, so Draft and BIM behave as if
the keys were built in: Shift+P holds the next point on the working plane normal,
Shift+Z holds it on the global Z axis. Both keys are momentary: the constraint
lasts as long as the keys are held. There is no workbench, toolbar or menu entry.
See :mod:`freecad.PlaneNormalConstraint.normal_constraint`.
"""

__version__ = "0.4.0"
