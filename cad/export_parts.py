"""Orient small parts, carrier and edge cap for printing and save them as Bambu 3MF files with stored
print settings per part (after stand.py; format see export_3mf.py)."""
import numpy as np
import trimesh

from export_3mf import BED, write

# Small parts are tiny: print solid, no supports.
SMALL = {
    "wall_loops": "3",
    "sparse_infill_density": "100%",
    "sparse_infill_pattern": "zig-zag",
    "top_shell_layers": "5",
    "bottom_shell_layers": "4",
    "enable_support": "0",
}
# The carrier lies flat, posts up, no overhang.
CLAMP = {
    "wall_loops": "3",
    "sparse_infill_density": "15%",
    "sparse_infill_pattern": "gyroid",
    "top_shell_layers": "5",
    "bottom_shell_layers": "4",
    "enable_support": "0",
}
# Edge cap: slot down, round side up. The roof of the slot (5.x mm) is bridged –
# supports inside the slot could not be removed, so they are off.
CAP = dict(CLAMP)


# Feet in TPU (non-slip, damping): disc on the bed, peg up, no supports
TPU = dict(CLAMP, wall_loops="4", sparse_infill_density="30%")


def load(name, fn=None):
    m = trimesh.load(f"out/{name}.stl")
    m.merge_vertices(digits_vertex=3)
    return fn(m) if fn else m


def dot_flange_down(m):
    v = m.vertices; lo = v[:, 0].min()
    wide_low = np.ptp(v[np.abs(v[:, 0] - lo) < 0.01][:, 1]) > 10
    m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2 * (-1 if wide_low else 1), [0, 1, 0]))
    return m


def row(parts, gap=8.0):
    """Parts side by side, the row centered on the bed, everything at z = 0."""
    width = sum(m.extents[0] for _, m, _ in parts) + gap * (len(parts) - 1)
    x = (BED - width) / 2
    out = []
    for name, m, settings in parts:
        m = m.copy()
        lo, hi = m.bounds
        m.apply_translation([x - lo[0], BED / 2 - (lo[1] + hi[1]) / 2, -lo[2]])
        assert m.bounds[1][0] <= BED and m.bounds[0][0] >= 0, f"{name} does not fit on the bed"
        out.append((name, m, settings))
        x += m.extents[0] + gap
    return out


def shift_y(parts, dy):
    for _, m, _ in parts:
        m.apply_translation([0, dy, 0])
    return parts


# Installation parts (wood PLA) on one plate: carrier, ledge, 3 pins (+1 spare), 2 dots
_carrier = shift_y(row([("Carrier", load("carrier_print"), CLAMP)]), 55)
_ledge = shift_y(row([("Ledge", load("ledge"), CLAMP)]), 5)
_small = shift_y(row([(f"Pin {i + 1}", load("pin"), SMALL) for i in range(4)]
                     + [("Dot power", load("dot", dot_flange_down), SMALL),
                        ("Dot mic", load("dot", dot_flange_down), SMALL)], gap=12), -20)
# microphone holder: both versions, only one of them gets used
_holders = [("Mic holder sound card", load("mic_holder_usb_print"), SMALL), ("Mic holder I2S", load("mic_holder_i2s_print"), SMALL)]
_mic = shift_y(row(_holders, gap=12), -60)
write("out/print_installation_parts.3mf", _carrier + _ledge + _small + _mic)
_all = trimesh.util.concatenate([m for _, m, _ in _carrier + _ledge + _small + _mic])
print("Installation parts:", np.round(_all.bounds, 1).tolist())
write("out/print_feet.3mf", row([(f"Foot {i + 1}", load("foot"), TPU) for i in range(4)], gap=10))
write("out/print_edge_cap.3mf", row([("Edge cap", load("edge_cap_250mm"), CAP)]))
print("Installation parts, feet, edge cap exported as 3MF")



# Test print microphone: corner of the base with the rails (same orientation as in the base) + both holders
from export_3mf import BASE_SETTINGS
write("out/print_test_mic.3mf", row([("Test back wall", load("test_mic_print"), BASE_SETTINGS)] + _holders))
write("out/print_test_rim.3mf", row([("Test window supports", load("test_rim_print"), BASE_SETTINGS)]))
write("out/print_mic_holders.3mf", row(_holders))
write("out/print_mic_holder_i2s.3mf", row(_holders[1:]))

# All parts except the base and the microphone holders (print_mic_holders.3mf, no room left) on one plate (wood PLA): bottom plate in front (behind the exclusion zone), behind it
# edge cap, carrier, ledge, pins, dots and feet (here in PLA, solid; TPU feet: print_feet.3mf).
from export_3mf import EXCLUDE_Y, PLATE_SETTINGS, place
FOOT_PLA = SMALL


def at_y(parts, y0):
    """Move a row so that its front edge is at y0; returns its back edge."""
    lo = min(m.bounds[0][1] for _, m, _ in parts)
    for _, m, _ in parts:
        m.apply_translation([0, y0 - lo, 0])
    return max(m.bounds[1][1] for _, m, _ in parts)


def plate_rows(rows, path):
    """Rows behind each other on one plate, starting behind the exclusion zone."""
    y, out = EXCLUDE_Y + 0.5, []
    for r in rows:
        y = at_y(r, y) + 4.0
        out += r
    for name, m, _ in out:
        lo, hi = m.bounds
        assert lo[0] >= 0 and hi[0] <= BED and lo[1] >= 0 and hi[1] <= BED, f"{name} does not fit on the bed"
    write(path, out)
    print(path, np.round(trimesh.util.concatenate([m for _, m, _ in out]).bounds, 1).tolist())


def bottom_plate_row():
    return [("Bottom plate", place(load("bottom_plate_print"), BED / 2, 0), PLATE_SETTINGS)]


def small_row():
    return row([(f"Pin {i + 1}", load("pin"), SMALL) for i in range(4)]
               + [("Dot power", load("dot", dot_flange_down), SMALL),
                  ("Dot mic", load("dot", dot_flange_down), SMALL)]
               + [(f"Foot {i + 1}", load("foot"), FOOT_PLA) for i in range(4)], gap=12)


plate_rows([bottom_plate_row(),
            row([("Edge cap", load("edge_cap_250mm"), CAP)]),
            row([("Carrier", load("carrier_print"), CLAMP)]),
            row([("Ledge", load("ledge"), CLAMP)]),
            small_row()], "out/print_all_parts.3mf")
# The same without the carrier, for those who printed it first; this leaves room for both microphone holders
plate_rows([bottom_plate_row(),
            row([("Edge cap", load("edge_cap_250mm"), CAP)]),
            row([("Ledge", load("ledge"), CLAMP)]),
            small_row(),
            row(_holders, gap=12)], "out/print_remaining_parts.3mf")

# Test print for V3: right part of the base + complete carrier (display fit, hooks, screws, boards, fan)
from export_3mf import BASE_SETTINGS
_test = [("Test base", place(load("test_base_print"), BED / 2, 0), BASE_SETTINGS)]
_y = at_y(_test, EXCLUDE_Y + 0.5) + 8.0
_test_carrier = row([("Carrier", load("carrier_print"), CLAMP)])
assert at_y(_test_carrier, _y) <= BED
write("out/print_test_v3.3mf", _test + _test_carrier)
write("out/print_carrier.3mf", row([("Carrier", load("carrier_print"), CLAMP)]))
print("Test print V3 and carrier exported")
