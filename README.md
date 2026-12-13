# Prompt-driven 3D modeling

This folder is set up for local, prompt-guided model creation and STL editing in VS Code. Keep the Python model as the editable source; treat STL files as import/export meshes.
The scripts require Python 3.10 or newer.

## Start here

In PowerShell, from this folder:

```powershell
.\setup.ps1
.\.venv\Scripts\python.exe .\tools\cad.py inspect .\haken_rogos.stl
.\.venv\Scripts\python.exe .\tools\cad.py export .\models\plate_example.py .\exports\plate_example.stl
.\.venv\Scripts\python.exe .\tools\cad.py validate .\exports\plate_example.stl
```

Open the exported STL in Bambu Studio to review the shape and print orientation.

## Workflow (Claude Code or Copilot)

1. Describe a part, or point at an STL: `/new-part ...` or `/stl-to-scad haken_rogos.stl <change>` (Claude Code), or the matching Copilot prompts.
2. The AI writes `scad/<name>.scad` (parametric), renders it to `exports/*_view.png`, looks at it, and exports a validated STL.
3. You preview/hand-edit the `.scad` in VS Code (OpenSCAD extensions; preview pane; Customizer for parameters) and open `exports/*.stl` in Bambu Studio.
4. For existing STLs: `section` (measure outlines/holes), `render`, rebuild as SCAD, `compare` against the original, then change.

```powershell
.\.venv\Scripts\python.exe .\tools\cad.py render .\haken_rogos.stl .\exports\haken_view.png
.\.venv\Scripts\python.exe .\tools\cad.py section .\haken_rogos.stl --axis z --at 0.5,2.5 --emit-scad 0.1
.\.venv\Scripts\python.exe .\tools\cad.py compare .\haken_rogos.stl .\exports\haken_rebuilt.stl --tolerance 2
```

OpenSCAD is a portable nightly in `tools/openscad/` (installed by `setup.ps1`, no admin needed).

## Ask Copilot

- Use `/create-3d-model` to create a parametric model or update one in `models/`.
- Use `/edit-stl` to inspect and make a non-destructive edit to an existing STL.
- Give dimensions in millimeters, and locate features relative to a face, edge, center, or the inspected mesh bounds.
- For an existing STL, Copilot creates a Python source file that loads the original and applies the requested change. The original remains untouched.

The workspace instructions and the `stl-cad` skill tell Copilot which local tools to use and how to export/check its work.

## Model source contract

Each model is a Python file under `models/` with a `build()` function returning a `trimesh.Trimesh` or `trimesh.Scene`. Keep dimensions as named parameters. Boolean unions and cuts use the installed Manifold backend:

```python
result = trimesh.boolean.difference([solid, cutter], engine="manifold")
```

STL has no unit metadata. This workspace uses millimeters by convention; do not silently rescale imported meshes.

## Commands

```powershell
# Inspect dimensions and mesh checks; inspection also works on imperfect source meshes.
.\.venv\Scripts\python.exe .\tools\cad.py inspect .\input.stl

# Export a model source to a new, checked STL.
.\.venv\Scripts\python.exe .\tools\cad.py export .\models\part.py .\exports\part.stl

# Require a watertight, consistently wound mesh with positive volume.
.\.venv\Scripts\python.exe .\tools\cad.py validate .\exports\part.stl
```

The exporter refuses to overwrite an existing file unless `--overwrite` is explicitly supplied. Do not use that option for original assets.

## Dependencies

The local `.venv` uses `trimesh` and `manifold3d`. `setup.ps1` reuses it when present; if those modules are unavailable, it installs the versions specified in `requirements.txt`.
