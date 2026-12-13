---
mode: agent
description: Rebuild an existing STL as editable parametric OpenSCAD, verify, and apply a change.
---

Follow the "STL -> SCAD" section of the `stl-cad` skill.

Source STL: ${input:source:Path to the input STL}
Requested change: ${input:change:Describe the change in mm}

Inspect, render, and section the STL; write `scad/<name>.scad`; export and `compare` it against the original; then apply the change in a separate export. Never alter the source STL.
