import pickle, numpy as np
parts = {p["name"]: np.array(p["v"]) for p in pickle.load(open("stock/smallfighter1.pkl", "rb")) if not p["name"].endswith("LOD1")}
frames = pickle.load(open("stock/vortex_pose.pkl", "rb"))
allp = []
for n in ["swivelDuct1", "swivelDuct2", "swivelDuct3", "afterburner_nozzle", "nozzle_vane_lower", "nozzle_vane_upper", "nozzle_retractPanel", "engine"]:
    if n not in parts: continue
    v = np.c_[parts[n], np.ones(len(parts[n]))]
    sw = np.vstack([(v @ np.array([list(r) for r in f[n]]).T)[:, :3] if n in f else v[:, :3] for f in frames])
    print(f"{n:20s} rest x {v[:,0].min():+.2f}..{v[:,0].max():+.2f}  swept x {sw[:,0].min():+.2f}..{sw[:,0].max():+.2f}  y {sw[:,1].min():+.2f}..{sw[:,1].max():+.2f}  z {sw[:,2].min():+.2f}..{sw[:,2].max():+.2f}")
