from __future__ import annotations

import argparse
import importlib.util
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Sequence

import trimesh


ROOT = Path(__file__).resolve().parents[1]


class CadError(RuntimeError):
    pass


def project_path(value: str) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = ROOT / path
    return path.resolve()


def load_mesh(path: Path) -> trimesh.Trimesh:
    if not path.is_file():
        raise CadError(f"Mesh file does not exist: {path}")
    loaded = trimesh.load(path, force="mesh", process=True)
    if not isinstance(loaded, trimesh.Trimesh):
        raise CadError(f"Expected a triangle mesh in {path}")
    if len(loaded.vertices) == 0 or len(loaded.faces) == 0:
        raise CadError(f"Mesh is empty: {path}")
    return loaded


def find_openscad() -> Path:
    candidates: list[Path] = []
    env = os.environ.get("OPENSCAD")
    if env:
        candidates.append(Path(env))
    candidates.extend(sorted((ROOT / "tools" / "openscad").glob("*/openscad.exe"), reverse=True))
    on_path = shutil.which("openscad")
    if on_path:
        candidates.append(Path(on_path))
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        if base:
            candidates.extend(sorted(Path(base).glob("OpenSCAD*/openscad.exe"), reverse=True))
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise CadError("OpenSCAD not found. Run .\\setup.ps1 or set the OPENSCAD environment variable.")


def run_openscad(scad: Path, output: Path, extra: Sequence[str] = ()) -> None:
    command = [str(find_openscad()), "--backend=manifold", *extra, "-o", str(output), str(scad)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=600)
    if result.returncode != 0 or not output.is_file():
        raise CadError("OpenSCAD failed:\n" + (result.stderr or result.stdout).strip())
    for line in result.stderr.splitlines():
        if "WARNING" in line or "ERROR" in line:
            print(line, file=sys.stderr)


def mesh_from_scad(path: Path) -> trimesh.Trimesh:
    if not path.is_file():
        raise CadError(f"Model source does not exist: {path}")
    with tempfile.TemporaryDirectory(prefix="scad_") as tmp:
        out = Path(tmp) / "out.stl"
        run_openscad(path, out)
        return load_mesh(out)


def mesh_from_model(path: Path) -> trimesh.Trimesh:
    if path.suffix.lower() == ".scad":
        return mesh_from_scad(path)
    if not path.is_file():
        raise CadError(f"Model source does not exist: {path}")

    root_text = str(ROOT)
    if root_text not in sys.path:
        sys.path.insert(0, root_text)

    spec = importlib.util.spec_from_file_location("copilot_cad_model", path)
    if spec is None or spec.loader is None:
        raise CadError(f"Could not load model source: {path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    build = getattr(module, "build", None)
    if not callable(build):
        raise CadError(f"{path} must define a callable build() function.")

    result = build()
    if isinstance(result, trimesh.Scene):
        result = result.dump(concatenate=True)
    if not isinstance(result, trimesh.Trimesh):
        raise CadError("build() must return a trimesh.Trimesh or trimesh.Scene.")
    return result


def validation_errors(mesh: trimesh.Trimesh) -> list[str]:
    errors: list[str] = []
    if len(mesh.vertices) == 0 or len(mesh.faces) == 0:
        return ["mesh has no vertices or faces"]
    if not bool(mesh.vertices.shape[1] == 3) or not bool(mesh.vertices.dtype.kind in "fiu"):
        errors.append("vertices are not 3D numeric coordinates")
    if not bool(mesh.vertices.size) or not all(math.isfinite(float(value)) for value in mesh.vertices.flat):
        errors.append("vertices contain non-finite coordinates")
        return errors
    if not mesh.is_watertight:
        errors.append("mesh is not watertight")
    if not mesh.is_winding_consistent:
        errors.append("face winding is inconsistent")
    volume = float(mesh.volume)
    if not math.isfinite(volume) or volume <= 0:
        errors.append(f"mesh volume must be positive and finite (got {volume})")
    return errors


def mesh_report(mesh: trimesh.Trimesh) -> str:
    extents = [float(value) for value in mesh.extents]
    bounds = [[float(value) for value in row] for row in mesh.bounds]
    components = len(mesh.split(only_watertight=False))
    volume = float(mesh.volume)
    return "\n".join(
        [
            f"Dimensions (mm): {extents[0]:.3f} x {extents[1]:.3f} x {extents[2]:.3f}",
            f"Bounds (mm): min={bounds[0]}, max={bounds[1]}",
            f"Volume (mm^3): {volume:.3f}",
            f"Vertices / faces: {len(mesh.vertices)} / {len(mesh.faces)}",
            f"Connected components: {components}",
            f"Watertight: {mesh.is_watertight}",
            f"Consistent winding: {mesh.is_winding_consistent}",
        ]
    )


def command_inspect(args: argparse.Namespace) -> int:
    path = project_path(args.mesh)
    mesh = load_mesh(path)
    print(f"Mesh: {path}")
    print(mesh_report(mesh))
    errors = validation_errors(mesh)
    if errors:
        print("Printability checks: " + "; ".join(errors))
    else:
        print("Printability checks: passed")
    return 0


def command_validate(args: argparse.Namespace) -> int:
    path = project_path(args.mesh)
    mesh = load_mesh(path)
    print(f"Mesh: {path}")
    print(mesh_report(mesh))
    errors = validation_errors(mesh)
    if errors:
        raise CadError("Validation failed: " + "; ".join(errors))
    print("Validation passed.")
    return 0


def command_export(args: argparse.Namespace) -> int:
    model_path = project_path(args.model)
    output_path = project_path(args.output)
    if output_path.suffix.lower() != ".stl":
        raise CadError("Output filename must end in .stl.")
    if output_path.exists() and not args.overwrite:
        raise CadError(
            f"Output already exists: {output_path}. Choose a new filename or pass --overwrite."
        )

    mesh = mesh_from_model(model_path)
    errors = validation_errors(mesh)
    if errors:
        raise CadError("Model did not produce a printable solid: " + "; ".join(errors))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{output_path.stem}.",
        suffix=".stl",
        dir=output_path.parent,
    )
    os.close(file_descriptor)
    temporary_path = Path(temporary_name)
    try:
        mesh.export(temporary_path, file_type="stl")
        exported = load_mesh(temporary_path)
        errors = validation_errors(exported)
        if errors:
            raise CadError("Exported STL failed validation: " + "; ".join(errors))
        temporary_path.replace(output_path)
    finally:
        temporary_path.unlink(missing_ok=True)

    print(f"Exported: {output_path}")
    print(mesh_report(exported))
    print("Validation passed.")
    return 0


VIEWS = {
    "iso": "0,0,0,60,0,30",
    "top": "0,0,0,0,0,0",
    "front": "0,0,0,90,0,0",
    "right": "0,0,0,90,0,90",
}


def command_render(args: argparse.Namespace) -> int:
    from PIL import Image  # installed with matplotlib

    source = project_path(args.source)
    output = project_path(args.output)
    if output.suffix.lower() != ".png":
        raise CadError("Output filename must end in .png.")
    if not source.is_file():
        raise CadError(f"Source does not exist: {source}")
    if output.exists() and not args.overwrite:
        raise CadError(f"Output already exists: {output}. Pass --overwrite to replace it.")
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="render_") as tmp:
        tmp_dir = Path(tmp)
        scad = source
        if source.suffix.lower() == ".stl":
            scad = tmp_dir / "view.scad"
            scad.write_text(f'import("{source.as_posix()}", convexity=10);\n', encoding="utf-8")
        elif source.suffix.lower() != ".scad":
            raise CadError("Source must be .stl or .scad.")
        tiles = []
        size = args.size
        for name, camera in VIEWS.items():
            png = tmp_dir / f"{name}.png"
            run_openscad(
                scad,
                png,
                ["--render", "--viewall", "--autocenter", "--projection=ortho",
                 f"--camera={camera},100", f"--imgsize={size},{size}",
                 "--colorscheme=Tomorrow"],
            )
            tiles.append(Image.open(png).convert("RGB"))
        sheet = Image.new("RGB", (size * 2, size * 2))
        for index, tile in enumerate(tiles):
            sheet.paste(tile, ((index % 2) * size, (index // 2) * size))
        sheet.save(output)
    print(f"Rendered views (top-left to bottom-right: {', '.join(VIEWS)}): {output}")
    return 0


def _planar_polygon(loops: list):
    from shapely.geometry import Polygon

    result = None
    for loop in loops:
        if len(loop) < 4:
            continue
        polygon = Polygon(loop).buffer(0)
        result = polygon if result is None else result.symmetric_difference(polygon)
    return result


def command_section(args: argparse.Namespace) -> int:
    import numpy as np

    mesh = load_mesh(project_path(args.mesh))
    axis = "xyz".index(args.axis.lower())
    keep = [i for i in range(3) if i != axis]
    labels = "xyz"
    positions = [float(v) for v in args.at.split(",")]
    bodies = mesh.split(only_watertight=False)
    if len(bodies) > 1:
        print(f"Note: mesh has {len(bodies)} separate bodies; slices are unions of per-body sections.")

    figure = None
    if args.output:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        figure, axes = plt.subplots(1, len(positions), figsize=(5 * len(positions), 5), squeeze=False)
        axes = axes[0]

    for index, position in enumerate(positions):
        normal = np.zeros(3)
        normal[axis] = 1.0
        origin = np.zeros(3)
        origin[axis] = position
        print(f"\n== Section {args.axis.lower()}={position} mm (plot axes: {labels[keep[0]]}, {labels[keep[1]]}) ==")
        # Slice each connected body separately (even-odd per body, union across bodies) so
        # overlapping fragments in converted/imperfect meshes do not cancel each other out.
        from shapely.ops import unary_union

        shapes = []
        for body in bodies:
            if not (body.bounds[0][axis] <= position <= body.bounds[1][axis]):
                continue
            path = body.section(plane_origin=origin, plane_normal=normal)
            if path is None:
                continue
            body_shape = _planar_polygon([np.asarray(loop)[:, keep].tolist() for loop in path.discrete])
            if body_shape is not None and not body_shape.is_empty:
                shapes.append(body_shape)
        shape = unary_union(shapes) if shapes else None
        if shape is None:
            print("No intersection.")
            continue
        if shape is None or shape.is_empty:
            print("No area.")
            continue
        polygons = list(shape.geoms) if hasattr(shape, "geoms") else [shape]
        polygons.sort(key=lambda item: item.area, reverse=True)
        if len(polygons) > args.max_regions:
            rest = polygons[args.max_regions:]
            print(f"{len(polygons)} regions; showing the {args.max_regions} largest "
                  f"({len(rest)} smaller ones, {sum(r.area for r in rest):.2f} mm^2 total, omitted; use --max-regions).")
            polygons = polygons[: args.max_regions]
        if args.emit_scad and polygons:
            main = polygons[0].simplify(args.emit_scad, preserve_topology=True)
            rings = [main.exterior, *main.interiors]
            points: list = []
            paths: list = []
            for ring in rings:
                coords = [(round(x, 3), round(y, 3)) for x, y in list(ring.coords)[:-1]]
                paths.append(list(range(len(points), len(points) + len(coords))))
                points.extend(coords)
            print(f"-- SCAD outline of the largest region (simplified, tolerance {args.emit_scad} mm; "
                  f"{len(points)} points; coordinates are {labels[keep[0]]},{labels[keep[1]]}) --")
            print(f"outline_points = {[list(pt) for pt in points]};")
            print(f"outline_paths = {paths};")
            print("polygon(outline_points, outline_paths);")
        for number, polygon in enumerate(polygons):
            minx, miny, maxx, maxy = polygon.bounds
            print(f"Region {number}: area={polygon.area:.2f} mm^2, bounds {labels[keep[0]]}[{minx:.2f},{maxx:.2f}] "
                  f"{labels[keep[1]]}[{miny:.2f},{maxy:.2f}], holes={len(polygon.interiors)}")
            for hole_number, ring in enumerate(polygon.interiors):
                coords = np.asarray(ring.coords)
                from shapely.geometry import Polygon
                hole = Polygon(coords)
                centre = np.asarray(hole.centroid.coords[0])
                radii = np.linalg.norm(coords - centre, axis=1)
                mean_radius = float(radii.mean())
                spread = float(radii.max() - radii.min())
                kind = "circle" if spread < 0.03 * mean_radius else "non-circular"
                print(f"  hole {hole_number}: {kind}, centre=({centre[0]:.2f}, {centre[1]:.2f}), "
                      f"mean radius={mean_radius:.2f} (diameter {2 * mean_radius:.2f}), "
                      f"bounds width={hole.bounds[2] - hole.bounds[0]:.2f}, height={hole.bounds[3] - hole.bounds[1]:.2f}")
            if figure is not None:
                ax = axes[index]
                x, y = polygon.exterior.xy
                ax.fill(x, y, color="#9bb7d4")
                for ring in polygon.interiors:
                    hx, hy = ring.xy
                    ax.fill(hx, hy, color="white")
                    ax.plot(hx, hy, color="#223", linewidth=0.8)
                ax.plot(x, y, color="#223", linewidth=0.8)
        if figure is not None:
            ax = axes[index]
            ax.set_aspect("equal")
            ax.set_title(f"{args.axis.lower()} = {position} mm")
            ax.set_xlabel(labels[keep[0]] + " (mm)")
            ax.set_ylabel(labels[keep[1]] + " (mm)")
            ax.grid(True, linewidth=0.3)

    if figure is not None:
        output = project_path(args.output)
        if output.exists() and not args.overwrite:
            raise CadError(f"Output already exists: {output}. Pass --overwrite to replace it.")
        output.parent.mkdir(parents=True, exist_ok=True)
        figure.tight_layout()
        figure.savefig(output, dpi=100)
        print(f"\nSaved section plot: {output}")
    return 0


def command_compare(args: argparse.Namespace) -> int:
    reference = load_mesh(project_path(args.reference))
    candidate = load_mesh(project_path(args.candidate))
    for name, mesh in (("reference", reference), ("candidate", candidate)):
        if not mesh.is_watertight:
            raise CadError(f"{name} mesh is not watertight; solid comparison is not reliable.")
    only_ref = trimesh.boolean.difference([reference, candidate], engine="manifold")
    only_cand = trimesh.boolean.difference([candidate, reference], engine="manifold")
    vol_ref = float(reference.volume)
    vol_cand = float(candidate.volume)
    miss = float(only_ref.volume) if len(only_ref.faces) else 0.0
    extra = float(only_cand.volume) if len(only_cand.faces) else 0.0
    print(f"Reference volume: {vol_ref:.2f} mm^3, candidate volume: {vol_cand:.2f} mm^3")
    print(f"Reference extents: {[round(float(v), 3) for v in reference.extents]}")
    print(f"Candidate extents: {[round(float(v), 3) for v in candidate.extents]}")
    print(f"Bounds delta (min/max, mm): {(candidate.bounds - reference.bounds).round(3).tolist()}")
    print(f"Missing from candidate: {miss:.2f} mm^3 ({100 * miss / vol_ref:.2f}% of reference)")
    print(f"Extra in candidate: {extra:.2f} mm^3 ({100 * extra / vol_ref:.2f}% of reference)")
    print(f"Symmetric difference: {100 * (miss + extra) / vol_ref:.2f}% of reference volume")
    if args.tolerance is not None:
        if 100 * (miss + extra) / vol_ref > args.tolerance:
            raise CadError(f"Difference exceeds {args.tolerance}% tolerance.")
        print("Within tolerance.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inspect, render, section, compare, validate, and export printable STL meshes."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_parser = subparsers.add_parser("inspect", help="Report mesh dimensions and checks.")
    inspect_parser.add_argument("mesh", help="STL path, relative to the workspace or absolute.")
    inspect_parser.set_defaults(handler=command_inspect)

    validate_parser = subparsers.add_parser("validate", help="Require a watertight printable mesh.")
    validate_parser.add_argument("mesh", help="STL path, relative to the workspace or absolute.")
    validate_parser.set_defaults(handler=command_validate)

    export_parser = subparsers.add_parser("export", help="Build a Python (.py) or OpenSCAD (.scad) model and export an STL.")
    export_parser.add_argument("model", help="Model source: .py defining build(), or .scad.")
    export_parser.add_argument("output", help="Destination STL path.")
    export_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace the destination if it exists. Never use this on an original STL.",
    )
    export_parser.set_defaults(handler=command_export)

    render_parser = subparsers.add_parser("render", help="Render a 2x2 sheet (iso/top/front/right) of an STL or SCAD to PNG.")
    render_parser.add_argument("source", help=".stl or .scad path.")
    render_parser.add_argument("output", help="Destination PNG path.")
    render_parser.add_argument("--size", type=int, default=600, help="Pixel size of each view.")
    render_parser.add_argument("--overwrite", action="store_true", help="Replace an existing PNG.")
    render_parser.set_defaults(handler=command_render)

    section_parser = subparsers.add_parser("section", help="Slice an STL and report outlines, holes and circle fits.")
    section_parser.add_argument("mesh", help="STL path.")
    section_parser.add_argument("--axis", default="z", choices=["x", "y", "z", "X", "Y", "Z"])
    section_parser.add_argument("--at", required=True, help="Comma-separated slice positions in mm, e.g. 1,5,10.")
    section_parser.add_argument("--output", help="Optional PNG plot of the slices.")
    section_parser.add_argument("--max-regions", type=int, default=6, help="Report at most this many regions per slice (largest first).")
    section_parser.add_argument("--emit-scad", type=float, metavar="TOL_MM",
                                help="Print an OpenSCAD polygon() of the largest region, simplified to this tolerance in mm (e.g. 0.05).")
    section_parser.add_argument("--overwrite", action="store_true", help="Replace an existing PNG.")
    section_parser.set_defaults(handler=command_section)

    compare_parser = subparsers.add_parser("compare", help="Volume/bounds/symmetric-difference between two STLs.")
    compare_parser.add_argument("reference", help="Original STL.")
    compare_parser.add_argument("candidate", help="Rebuilt STL.")
    compare_parser.add_argument("--tolerance", type=float, help="Fail if symmetric difference exceeds this percent of reference volume.")
    compare_parser.set_defaults(handler=command_compare)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except (CadError, ImportError, OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
