// Pixel 11 Pro camera plate - parametric rebuild of pixel11pro_kameraplatte_mit_rand_v4.stl
// Units: mm. Original coordinate frame preserved. +Y = top (long hole side).

/* [Plate] */
base_t      = 0.6;      // flat plate thickness
thickness   = 1;        // total height incl. raised rings
ring_wall   = 0.3;      // raised ring width around lens holes
plate_h     = 24.8;     // outer height (Y)
plate_cy    = 1.0333;   // outer centre Y
cap_x_left  = -20.639;  // centre of left end cap
cap_x_right = 20.361;   // centre of right end cap

/* [Holes] */
hole_shift_y = 1;       // move ALL holes up (+Y) by this amount; 0 = original

// [x, y, radius] of the round holes (original positions)
round_holes = [
  [-21.18,  0.12, 4.15, 1],   // 4th element: 1 = has raised ring
  [ -7.69,  0.31, 5.39, 1],
  [  6.91,  0.13, 6.76, 1],   // big lens
  [ 22.50,  0.16, 5.15, 1],
  [ 15.84, -6.99, 2.14, 0],   // small bottom hole
  [-15.15,  7.30, 1.58, 0]    // small top-left hole
];

// Long hole (slot): centre y, radius, x of the two end-circle centres
slot_y  = 7.43;
slot_r  = 1.57;
slot_x1 = 14.75;
slot_x2 = 19.06;

$fn = 128;

module plate2d() {
  hull() {
    translate([cap_x_left,  plate_cy]) circle(r = plate_h/2);
    translate([cap_x_right, plate_cy]) circle(r = plate_h/2);
  }
}

module holes2d() {
  translate([0, hole_shift_y]) {
    for (h = round_holes) translate([h[0], h[1]]) circle(r = h[2]);
    hull() {
      translate([slot_x1, slot_y]) circle(r = slot_r);
      translate([slot_x2, slot_y]) circle(r = slot_r);
    }
  }
}

difference() {
  union() {
    linear_extrude(height = base_t) plate2d();
    // raised rings around the lens holes
    translate([0, hole_shift_y, 0])
      for (h = round_holes) if (h[3] == 1)
        translate([h[0], h[1], 0])
          cylinder(r = h[2] + ring_wall, h = thickness);
  }
  // all holes through everything
  translate([0, 0, -1]) linear_extrude(height = thickness + 2) holes2d();
}
