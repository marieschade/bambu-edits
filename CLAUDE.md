# 3D modeling workspace (Bambu printer, millimeters)

@.github/copilot-instructions.md
@.github/skills/stl-cad/SKILL.md

## Claude specifics
- Always use `.\.venv\Scripts\python.exe .\tools\cad.py ...` (commands: inspect, section, render, compare, export, validate). OpenSCAD is portable in `tools/openscad/` and found automatically.
- Preferred source format is OpenSCAD in `scad/` (user can preview/hand-edit it). Use Python in `models/` only for mesh-heavy work.
- Look at your work: run `cad.py render <file> exports/<name>_view.png --overwrite` and read the PNG before reporting. Do not report a result you have not rendered and validated.
- Slash commands: `/stl-to-scad <stl> <change>` and `/new-part <description>`.
- Never modify original STLs in the project root. Outputs go to `exports/` with a new name; render PNGs go to `exports/`.
