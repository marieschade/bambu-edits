# 3D modeling workspace instructions

- Use the workspace `.venv` Python environment and the local `trimesh` + `manifold3d` stack. Do not spend turns rediscovering or reinstalling libraries.
- Read `.github/skills/stl-cad/SKILL.md` before creating or editing a 3D model.
- STL coordinates are unitless; for this workspace, treat them as millimeters unless the user says otherwise. Do not silently scale or reorient an input mesh.
- Never modify an input STL. Create a source model and export a new result under `exports/`.
- Preferred source: OpenSCAD in `scad/` (previewable and hand-editable in VS Code). Python models in `models/` (must define `build()` returning a `trimesh.Trimesh` or `Scene`) are for mesh-heavy work. Keep dimensions as named parameters at the top of the file.
- For solid unions and cuts, use `trimesh.boolean` with `engine="manifold"`. Do not add dependencies without a concrete need.
- Run `.\.venv\Scripts\python.exe .\tools\cad.py inspect <input.stl>` before editing an existing mesh.
- Export with `.\.venv\Scripts\python.exe .\tools\cad.py export <model.py|model.scad> .\exports\<name>.stl`. The exporter checks both the generated mesh and the written STL; it refuses to overwrite an existing output unless explicitly asked.
- Report the output path, dimensions, and validation result. If validation fails, fix the model; do not silently repair, claim success, or weaken the checks.

- Visually check geometry with `cad.py render <stl|scad> exports\<name>_view.png` (2x2 sheet: iso/top/front/right) and look at the PNG; use `cad.py section` for measurements and `cad.py compare` to verify a rebuilt model against an original.
