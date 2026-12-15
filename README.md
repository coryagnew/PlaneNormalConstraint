# Plane Normal Constraint — a FreeCAD addon

Adds two momentary constraints to the Draft and BIM drawing tools, so a polyline (or line, or any tool that asks for points) can leave the working plane without leaving the tool:

- **Shift+P** — the next segment is **perpendicular to the working plane**, that is, along its normal.
- **Shift+Z** — the next segment is **parallel to the global Z axis**, that is, vertical in the document, whatever the working plane is.

Hold the keys while you pick points, and the constraint is gone again as soon as you let go.

FreeCAD's Draft tools already let you constrain the next point along the working plane's X and Y axes (`X` / `Y` in-command shortcuts, `Shift+X` / `Shift+Y`). Draft's Z constraint exists too, but only behind its own task-panel shortcuts, and it always follows the working plane normal. This addon puts that constraint on **Shift+P**, and adds **Shift+Z** for the global Z axis.

There is **no workbench, no toolbar and no menu**. The addon is a key filter: it loads with FreeCAD and changes nothing in the interface except the keys. Draft and BIM behave as if the chords were built in.

## What it does

While a Draft or BIM tool is running and waiting for the next point:

- **Hold Shift+P** to lock the point to the working plane normal — the in-plane position stays at the previous point and only the distance off the plane changes, so the segment is perpendicular to the working plane.
- **Hold Shift+Z** to lock the point to the global Z axis — the next segment is vertical in the document, even when the working plane is tilted or aligned to a face.
- Let go of either chord to release it, and the next point is free again.
- Both chords are momentary, like holding a modifier: nothing is left switched on, and an X, Y or Z constraint that was active before the chord went down is restored when you let go. A key held down does not toggle anything: the constraint stays on until you let go.

With the default XY working plane the two keys do the same thing, because the plane normal is the global Z axis. With a working plane aligned to a face, Shift+P draws normal to that face and Shift+Z draws vertical.

## Install

This addon needs **FreeCAD 1.1 or later**, because it uses the `freecad/` package layout that 1.1 reads. Copy this folder into your FreeCAD user `Mod` directory and restart FreeCAD:

| FreeCAD | Path |
| --- | --- |
| 1.1 | `%APPDATA%\FreeCAD\v1-1\Mod\` (`~/.local/share/FreeCAD/v1-1/Mod/`, `~/Library/Application Support/FreeCAD/v1-1/Mod/`) |
| 1.2 | `%APPDATA%\FreeCAD\v1-2\Mod\` (`~/.local/share/FreeCAD/v1-2/Mod/`, `.../FreeCAD/v1-2/Mod/`) |

Each FreeCAD series reads its **versioned** `Mod` folder; the unversioned `Mod` belongs to FreeCAD 1.0, which this addon does not support. If you keep several versions installed, copy the addon into the folder of the version you actually run (or into each of them).

On Windows, from Git Bash:

```bash
cp -r . "$APPDATA/FreeCAD/v1-1/Mod/PlaneNormalConstraint"
```

The folder must be named `PlaneNormalConstraint` and contain `package.xml`. While developing, link the folder instead of copying it so edits are picked up on restart.

## Use

1. Switch to the **Draft** or **BIM** workbench.
2. Start the **Polyline** tool (`Draft_Wire`) or any other tool that picks points.
3. Pick the first point — a previous point is required before a constraint can act.
4. Hold **Shift+P** for a segment perpendicular to the working plane, or **Shift+Z** for one parallel to the global Z axis. With Shift+P the task panel only leaves the Z field enabled, just like Draft's own axis constraints.
5. Pick the next point: it stays on the constraint line through the previous point.
6. Let go of the keys and carry on — the following segments are unconstrained again.

## Notes and limitations

- Only active while a Draft/BIM tool owns the task panel; otherwise the keys are passed through untouched. `Ctrl+Shift+Z`, `Alt+Shift+Z` and `Meta+Shift+Z` are never intercepted, and neither are the `P` versions.
- Key autorepeat is swallowed, so holding a chord cannot re-trigger the constraint, and Draft's own sticky `Z` in-command shortcut is never fired by the held key (not even if `Shift` is released before the letter). If FreeCAD loses focus while a chord is down, the constraint is released.
- Shift+P uses Draft's own mask `"z"`, so it follows the current working plane, including a tilted or face-aligned one, and the document's "global mode" setting. Shift+Z puts the direction vector `(0, 0, 1)` in the snapper instead, which is the mechanism Draft uses when you lock the current angle. The task panel has no name for a vector mask, so for Shift+Z all its fields stay enabled.
- Requires the Draft workbench to be loaded (it is a core workbench, so it always is) and a FreeCAD build whose Draft task panel exposes the `constrain()` axis toggler and whose snapper accepts a direction vector. If the toggler is missing the addon sets the snapper mask directly; if the snapper refuses a vector, Shift+Z falls back to the working plane normal.
- Nothing is monkey-patched: the addon drives the same API Draft's own X/Y/Z shortcuts use.

## How it is put together

```
PlaneNormalConstraint/
├─ package.xml                       metadata read by the Addon Manager
├─ README.md, LICENSE-Code
├─ Resources/Icons/*.svg             addon icon for the Addon Manager
└─ freecad/PlaneNormalConstraint/
   ├─ __init__.py
   ├─ init_gui.py                    installs the key filter at GUI start
   ├─ hotkey.py                      QApplication event filter for Shift+P and Shift+Z
   └─ normal_constraint.py           the Draft-facing logic, no FreeCAD imports
```

- `init_gui.py` is the entry point FreeCAD runs when the GUI starts. It only installs the hotkey. It registers no workbench, because the key filter is application-wide: a workbench would add an entry to the workbench selector and would not make the key any easier to use.
- `normal_constraint.py` finds `FreeCADGui.draftToolBar`, checks `draftToolBar.sourceCmd` to tell whether a tool is running, and sets the constraint: the panel's `constrain("z")` for Shift+P, or `Snapper.mask = Vector(0, 0, 1)` for Shift+Z. `hold()`/`release_hold()` remember the constraint that was active before the chord and put it back afterwards.
- `hotkey.py` installs one filter on the `QApplication` so the chords are seen whether the 3D view or a task-panel field has focus. It applies the constraint on key-down and removes it on key-up, and ignores autorepeat.

To use different keys, edit `_mode_for()` in `hotkey.py` (for example `Key_Q` to add a chord on `Shift+Q`).

## Troubleshooting

**Shift+P or Shift+Z does nothing.**

1. Start a Draft or BIM tool and pick a first point — the keys do nothing while no tool is asking for points.
2. Check the folder is not nested: `…\Mod\PlaneNormalConstraint\package.xml` must exist. A folder like `…\Mod\PlaneNormalConstraint\PlaneNormalConstraint\package.xml` is invisible to FreeCAD.
3. Check the folder matches your FreeCAD version (see the table above).
4. Only one copy: FreeCAD prints `2 entries found for module 'planenormalconstraint'` when it sees the addon twice (for example in a user `Mod` folder and in `C:\Program Files\FreeCAD 1.x\Mod`). Delete the copy you do not want.
5. In FreeCAD, open **View → Panels → Report view** and look for a line starting with `Plane Normal:`. To see whether FreeCAD found the addon at all, run this in the Python console:

```python
import freecad.PlaneNormalConstraint as m; print(m.__file__)
```

A `ModuleNotFoundError` means FreeCAD did not find the folder; a path means it did.

## Publishing

This folder is the package root: `package.xml` sits next to `freecad/`, so it can go into a repository as it is. The manifest names the maintainer, the MIT license and the addon icon, declares the internal `draft` dependency, and needs FreeCAD 1.1 or later (`<freecadmin>1.1.0</freecadmin>`).

The two `<url>` tags in `package.xml` point at `https://github.com/CoryAgnew/PlaneNormalConstraint` on branch `main`. If the repository moves, or the release branch has another name, change both tags: the `branch` attribute must name the branch that holds this `package.xml`.

To publish:

1. Put this folder in a public repository at that URL, with `package.xml` at the top level, and add the `freecad` and `addon` topics to it.
2. Users can install it with **Tools → Addon manager → Configure → Add custom repository**, using the repository URL, or by copying the folder into `Mod` as above.
3. To be listed in every user's Addon Manager, open an "Addon - Addition" issue at <https://github.com/FreeCAD/Addons/issues/new/choose>. The repository must be at least 30 days old, and the team reviews the addon before it is listed.
4. Bump `<version>` and `<date>` in `package.xml` for every published change, or users see an update that installs the same version.

## License

MIT for the code, see `LICENSE-Code`. Icons are part of the same license.
