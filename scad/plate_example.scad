// Editable parametric example: a flat plate with two through-holes. All dimensions in mm.
/* [Plate] */
plate_length = 80;
plate_width = 40;
plate_thickness = 4;

/* [Holes] */
hole_diameter = 5;
hole_spacing = 60;

/* [Quality] */
$fn = 64;

difference() {
    cube([plate_length, plate_width, plate_thickness], center = true);
    for (x = [-hole_spacing / 2, hole_spacing / 2])
        translate([x, 0, 0])
            cylinder(d = hole_diameter, h = plate_thickness + 2, center = true);
}
