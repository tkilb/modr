# Side cutaway of the nose bay under the pilot (owner, 2026-12-30): the gear as stowed now, against a flat-wheel stow below the cockpit floor.
# Heights and stations are the game's, in metres. The cockpit dots come from the scratch dump of the game's own meshes.
#   python3 -I tools/nose_bay_fit.py <pilot.pkl> <out.svg>
import json, os, pickle, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pilot = pickle.load(open(sys.argv[1], "rb")); parts = json.load(open(os.path.join(ROOT, "plugin", "vagabond_gear.json")))["parts"]
S, Z0, Y0 = 400, 7.5, 1.25                                   # nose to the left
def P(z, y): return (60 + (Z0 - z)*S, 80 + (Y0 - y)*S)
def dot(z, y, c, r=1.6): x, v = P(z, y); return f'<circle cx="{x:.0f}" cy="{v:.0f}" r="{r}" fill="{c}"/>'
def line(pts, c, w=3, dash=""): return f'<polyline points="{" ".join("%.0f,%.0f" % P(*p) for p in pts)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-dasharray="{dash}" stroke-linejoin="round"/>'
def text(z, y, s, c="#222", size=22): x, v = P(z, y); return f'<text x="{x:.0f}" y="{v:.0f}" font-family="sans-serif" font-size="{size}" fill="{c}">{s}</text>'
def box(z0, z1, y0, y1, c, r): x, v = P(z1, y1); return f'<rect x="{x:.0f}" y="{v:.0f}" width="{(z1-z0)*S:.0f}" height="{(y1-y0)*S:.0f}" rx="{r*S:.0f}" fill="{c}" fill-opacity=".45" stroke="{c}" stroke-width="3"/>'
o = []
for name, c in (("cockpit_F_int_simple", "#7a8899"), ("EjectionSeat", "#44546a")):
    o += [dot(p[2], p[1], c) for p in pilot[name] if abs(p[0]) < .36]
o += [line([(6.05, .12), (5.95, .62)], "#3a7d44", 16), line([(6.05, .12), (6.5, .2), (6.75, -.28)], "#3a7d44", 16), dot(5.93, .80, "#3a7d44", 46), text(6.05, 1.08, "pilot (schematic)", "#3a7d44")]
for p in parts:
    if not p["name"].startswith("nose_"): continue
    m = p["frames"][-1]
    o += [dot(sum(m[8+c]*v[c] for c in range(3)) + m[11] + 1.71, sum(m[4+c]*v[c] for c in range(3)) + m[7], "#d1341f") for v in p["vertices"]]
o += [line([(4.77, -.98), (5.4, -.96), (6.2, -.92), (6.59, -.92)], "#111", 5), text(7.35, -1.12, "shut doors (belly)")]
o += [line([(4.77, .06), (6.59, .06)], "#d1341f", 3, "10 8"), text(7.45, .09, "bay ceiling now", "#d1341f")]
o += [line([(4.77, .06), (5.55, .06), (5.58, -.47), (6.59, -.47)], "#1565c0", 5), text(7.45, -.44, "proposed ceiling", "#1565c0")]
hinge, wheel = (5.11, -.62), (5.96, -.62)
o += [line([hinge, wheel], "#1565c0", 22), box(wheel[0]-.28, wheel[0]+.28, -.735, -.505, "#1565c0", .08), dot(*hinge, "#1565c0", 14),
      text(7.45, -.66, "proposed: wheel flat", "#1565c0"), text(5.4, -.14, "stowed now", "#d1341f"), text(5.3, .60, "cockpit and seat", "#44546a")]
o += [text(7.45, 1.18, "Nose bay, side view, gear up (nose to the left)", size=30)]
open(sys.argv[2], "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="1300" height="1100"><rect width="1300" height="1100" fill="#fff"/>{"".join(o)}</svg>')
