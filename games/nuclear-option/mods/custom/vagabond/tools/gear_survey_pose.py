# Pose every aircraft's nose and left main leg down and stowed, from the values on the prefabs' LandingGear
# components, and measure them. Writes out/gear_survey/posed.pkl and measures.json.
#   .venv/bin/python -I tools/gear_survey_pose.py
import pickle, json, re
import numpy as np
D = "out/gear_survey"
# key: (display name, {leg: (strut node, hinge, sliding part, fold deg, twist deg, hinge travel)})   Unity axes
def L(s, h, u, fold, twist=0, move=(0, 0, 0)): return (s, h, u, fold, twist, move)
G = {
 "Fighter1": ("FS-12 Revoker", {"nose": L("gear_F", "gearHinge_F", "gear_F_unsprung", 95), "main": L("gear_L_sprung", "gearHinge_L", "gear_L_unsprung", -89, 73)}),
 "SmallFighter1": ("FS-20 Vortex", {"nose": L("gear_F", "gearHinge_F", "gear_F_unsprung", 95), "main": L("gear_L_sprung", "gearHinge_L", "gear_L_unsprung", -89, 73)}),
 "Multirole1": ("KR-67 Ifrit", {"nose": L("gear_F_sprung", "gearHinge_F", "gear_F_unsprung", 92), "main": L("gear_L_sprung", "gearHinge_L", "gear_L_unsprung", -100, -30)}),
 "VTOLTrainer1": ("VT-7 Vagrant", {"nose": L("VTOLTrainer1_gear_F_sprung", "gearHinge_F", "VTOLTrainer1_gear_F_unsprung", 95), "main": L("gear_L_sprung1", "gearHinge_L", "VTOLTrainer1_gear_L_unsprung", -94, -90, (0, 0, -.35))}),
 "trainer": ("TA-30 Compass", {"nose": L("gear_F_sprung", "gearhinge_F", "gear_F_unsprung", 95), "main": L("gear_L_sprung", "gearhinge_L", "gear_L_unsprung", -100, 0, (0, 0, -.4))}),
 "CAS1": ("A-19 Brawler", {"nose": L("gear_F_sprung", "gearhinge_F", "gear_F_unsprung", -85), "main": L("gear_L_sprung", "gearHinge_L", "gear_L_unsprung", -93)}),
 "EW1": ("EW-25 Medusa", {"nose": L("EW1_gear_F_sprung", "gear_hinge_F", "EW1_gear_F_unsprung", 93, 0, (0, 0, .2)), "main": L("gear_L", "gear_hinge_L", "gear_L_unsprung", -95, -90, (0, 0, -.2))}),
 "COIN": ("CI-22 Cricket", {"nose": L("COIN_gear_F", "gearHinge_F", None, -100), "main": L("COIN_gear_L", "gearhinge_L", None, -90)}),
 "UCAV1": ("Q-4D Hammerhead", {"nose": L("gear_F_sprung", "gearHinge_F", "gear_F_unsprung", 95, 0, (0, 0, .2)), "main": L("gear_L_sprung", "gearHinge_L", "gear_L_unsprung", -95, 0, (0, 0, -.05))}),
 "FastBomber1": ("Alkyon AB-4", {"nose": L("gear_F", "gearhinge_F", "gear_unsprung_F", 92, 0, (0, .2, .1)), "main": L("gear_L", "gearHinge_L", "bogey", -88, 0, (0, .1, -.1))}),
 "Darkreach": ("SFB-81 Darkreach", {"nose": L("gear_F", "gearhinge_F", "gear_unsprung_F", 92), "main": L("gear_L", "gearhinge_L", "bogey", -89, 90, (0, 0, -1))}),
 "CargoJet1": ("C-75 Mercator", {"nose": L("gear_F", "gearhinge_F", "gear_unsprung_F", 92, 0, (0, 0, .5)), "main": L("gear_L", "gearhinge_L2", "bogey", 4, 0, (0, 1.4, 0))}),
 "QuadVTOL1": ("VL-49 Tarantula", {"nose": L("gear_F", "gearhinge_F", "gear_unsprung_F", -6, 0, (0, 1, 0)), "main": L("gear_L", "gearhinge_L", "bogey", 6, 0, (0, .9, 0))}),
 "UtilityHelo1": ("UH-90 Ibis", {"nose": L("gear_F", "gearHinge_F", "unsprung", -90, 0, (0, 0, -.5)), "main": L("utilityHelo1_gear_L_arm", "gearHinge_L", None, 47)}),
 "AttackHelo1": ("SAH-46 Chicane", {"nose": L("attackHelo1_gear_R", "gearHinge_R", None, 90), "main": L("attackHelo1_gear", "gearHinge_L2", None, 40)}),
}
SKIP = r"door|LOD[1-9]|bay|light|chock|slime|colmesh|^Cube|^Sphere|flare|effects"
LINK = r"arm|IK|elbow|Constraint"                              # braces the game aims at a point: not rigid with the leg
def rot(axis, deg):
    a = np.radians(deg); x, y, z = axis / np.linalg.norm(axis)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a)*K + (1 - np.cos(a))*K @ K

# side braces (movingParts): the game turns each one so that its local +Z looks at a fixed point on the airframe
AIM = {"Fighter1": {"nose": ("gear_F_arm", "gear_F_armTarget"), "main": ("gear_L_arm", "gear_armtarget_L")},
       "Multirole1": {"nose": ("gear_arm_F", "gear_F_armTarget"), "main": ("gear_L_arm", "gear_L_armTarget")},
       "VTOLTrainer1": {"nose": ("VTOLTrainer1_gear_F_arm", "gear_F_armTarget"), "main": ("arm", "armTarget")},
       "CAS1": {"main": ("gear_L_arm", "armTarget_L")},
       "EW1": {"nose": ("EW1_gear_F_arm", "gear_F_armTarget"), "main": ("gear_L_arm", "gear_L_armTarget")}}
def look(fwd):
    z = fwd/np.linalg.norm(fwd); x = np.cross([0., 1, 0], z); x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])
def aim(rows, arm, target):
    r = next((r for r in rows if r["path"].split("/")[-1] == arm[0]), None)
    if r is None: return
    m = arm[1]; loc = (np.c_[np.array(r["v"]), np.ones(len(r["v"]))] @ np.linalg.inv(m).T)[:, :3]
    down = m[:3, 3]; r["v"] = (loc @ look(target - down).T + down).tolist()
out, measures = {}, {}
for key, (label, legs) in G.items():
    d = pickle.load(open(f"{D}/{key}.pkl", "rb"))
    N = [(n["path"], np.array(n["m"])) for n in d["nodes"]]
    out[key] = dict(label=label, legs={}); measures[label] = {}
    for leg, (strut, hinge, slide, fold, twist, move) in legs.items():
        sp = next((p for p, _ in N if p.split("/")[-1] == strut), None)
        hm = next((m for p, m in N if p.split("/")[-1] == hinge), None)
        if sp is None: print("missing", key, strut); continue
        sm = dict(N)[sp]
        if hm is None: hm = sm
        parts = [p for p in d["parts"] if (p["path"] == sp or p["path"].startswith(sp + "/")) and
                 not any(re.search(SKIP, s, re.I) for s in p["path"][len(sp):].split("/") if s)]
        H = hm[:3, 3]; R = hm[:3, :3] / np.linalg.norm(hm[:3, :3], axis=0)
        fx = R @ rot(np.array([1., 0, 0]), fold) @ np.linalg.inv(R)
        up = sm[:3, 1] / np.linalg.norm(sm[:3, 1])
        um = next((m for p, m in N if slide and p.startswith(sp + "/") and p.split("/")[-1] == slide), None)
        mirror = np.sign(np.linalg.det(sm[:3, :3]))
        tw = rot(up, twist*mirror)
        rows = []
        for p in parts:
            v = np.array(p["v"]); q = v.copy()
            rel = p["path"][len(sp):]
            if um is not None and twist and re.search(rf"/{slide}(/|$)", rel):
                q = (q - um[:3, 3]) @ tw.T + um[:3, 3]
            q = (q - H) @ fx.T + H + np.array(move)
            last = p["path"].split("/")[-1]
            rows.append(dict(p, up=q.tolist(), wheel=bool(re.search(r"wheel", last, re.I) and not re.search("gear", p["mesh"], re.I)),
                             link=bool(rel and re.search(LINK, last))))
        if leg in AIM.get(key, {}):
            arm, tname = AIM[key][leg]
            am = next(m for p, m in N if p.startswith(sp + "/") and p.split("/")[-1] == arm)
            tgt = [m[:3, 3] for p, m in N if p.split("/")[-1] == tname]
            aim(rows, (arm, am), min(tgt, key=lambda t: abs(t[0] - am[0, 3])))
        wheels = [r for r in rows if r["wheel"]]
        if not wheels:                                          # fixed wheels modelled into the strut
            print("no separate wheel", key, leg)
        out[key]["legs"][leg] = dict(parts=rows, hinge=H.tolist())
        m = {"fold_deg": fold, "twist_deg": twist, "hinge_travel_xyz_right_up_fwd": move}
        if wheels:
            v = np.array(wheels[0]["v"]); size = np.ptp(v, axis=0); c = (v.max(0) + v.min(0))/2
            cu = np.array(wheels[0]["up"]); cu = (cu.max(0) + cu.min(0))/2
            m.update(wheels_on_leg=len(wheels), wheel_dia=round(float(max(size[1], size[2])), 3), wheel_width=round(float(size[0]), 3),
                     hinge_to_axle=round(float(np.linalg.norm(c - H)), 2), hinge_height_over_ground=round(float(H[1] - v[:, 1].min()), 2),
                     axle_down_from_hinge_right_up_fwd=(c - H).round(2).tolist(), axle_stowed_from_hinge_right_up_fwd=(cu - H).round(2).tolist())
        rigid = [r for r in rows if not r["link"]] or rows
        for tag, f in (("down", "v"), ("stowed", "up")):
            a = np.concatenate([np.array(r[f]) for r in rigid])
            x, y, z = np.ptp(a, axis=0)
            m[f"{tag}_box_width_height_length"] = [round(float(x), 2), round(float(y), 2), round(float(z), 2)]
        measures[label][leg] = m
pickle.dump(out, open(f"{D}/posed.pkl", "wb"))
json.dump(measures, open(f"{D}/measures.json", "w"), indent=1)
for a, legs in measures.items():
    for leg, m in legs.items():
        print(f"{a:18} {leg:4} " + " ".join(f"{k.split('_xyz')[0].replace('_right_up_fwd','').replace('_width_height_length','')}={v}" for k, v in m.items()))
