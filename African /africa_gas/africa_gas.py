"""Africa gas network v0 - Tkinter map viewer and GeoJSON builder (standard library only).
Run: python africa_gas.py            (first run downloads borders and power plants)
     python africa_gas.py --export   (write output/*.geojson without the GUI)
Pipeline and LNG routes are hand-placed APPROXIMATIONS to be verified."""
import csv, json, math, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "data"
URLS = {  # Natural Earth (public domain); WRI Global Power Plant Database (CC BY 4.0, dated)
 "countries.geojson": "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson",
 "plants.csv": "https://raw.githubusercontent.com/wri/global-power-plant-database/master/output_database/global_power_plant_database.csv"}

# name | status (O operating, C construction, P proposed) | lon,lat; lon,lat; ...
PIPES = """
Medgaz (Algeria-Spain)|O|3.3,32.9; -0.3,34.0; -1.4,35.3; -2.4,36.8
Maghreb-Europe (Algeria-Morocco-Spain)|O|3.3,32.9; 0,33.8; -2,34.6; -5.5,35.8; -5.6,36.0
Transmed (Algeria-Tunisia-Italy)|O|3.3,32.9; 6.9,34.0; 8.6,35.2; 11.0,37.0; 12.6,37.6
Algeria In Salah-Hassi R'Mel|O|2.5,27.2; 3.0,30.5; 3.3,32.9
Algeria Hassi R'Mel-Skikda|O|3.3,32.9; 5.8,34.8; 6.9,36.9
Algeria Hassi R'Mel-Arzew|O|3.3,32.9; 1.3,34.6; -0.3,35.8
Greenstream (Libya-Italy)|O|12.2,32.9; 12.8,35.0; 14.25,37.06
Libya coastal line|O|20.3,30.4; 19.0,30.4; 15.1,32.3; 13.2,32.9; 12.2,32.9
Egypt Western Desert-Alexandria|O|27.2,31.3; 29.9,31.2
Egypt Delta-Cairo-Upper Egypt|O|29.9,31.2; 31.2,30.1; 31.1,27.2; 32.6,26.0; 32.9,24.1
Arab Gas Pipeline (Egypt section)|O|32.3,31.0; 33.8,31.1; 34.0,29.8; 34.9,29.5
WAGP Nigeria-Benin-Togo-Ghana|O|3.2,6.45; 2.4,6.3; 1.2,6.0; 0.02,5.66; -1.66,4.97
Nigeria Escravos-Lagos|O|5.2,5.6; 5.6,6.3; 4.0,6.8; 3.2,6.45
Nigeria OB3|C|6.7,5.3; 5.6,6.3
Nigeria AKK (Ajaokuta-Kano)|C|6.7,7.55; 7.5,9.1; 7.4,10.5; 8.5,12.0
Cote d'Ivoire offshore-Abidjan|O|-4.0,4.9; -4.0,5.3
Tanzania Mtwara-Dar es Salaam|O|40.2,-10.3; 39.4,-8.9; 39.3,-6.8
ROMPCO (Mozambique-South Africa)|O|35.0,-21.7; 32.6,-24.0; 31.5,-25.4; 29.2,-26.5
Trans-Saharan (Nigeria-Niger-Algeria)|P|8.5,12.0; 8.0,17.0; 5.5,22.8; 2.5,27.2; 3.3,32.9
Nigeria-Morocco Atlantic|P|3.2,6.45; -4.0,4.8; -10.8,6.2; -17.4,14.7; -16.0,21.0; -13.2,27.1; -5.5,35.8
"""
# name | status | lon,lat | export/import
LNG = """
Arzew|O|-0.3,35.85|export
Skikda|O|6.95,36.9|export
Damietta|O|31.75,31.47|export
Idku|O|30.35,31.35|export
Bonny (NLNG)|O|7.15,4.43|export
Punta Europa (Eq. Guinea)|O|8.7,3.78|export
Hilli Kribi (Cameroon)|O|9.9,2.9|export
Soyo (Angola)|O|12.35,-6.1|export
Congo FLNG|O|11.7,-4.9|export
Coral South (Mozambique)|O|40.9,-11.0|export
Tortue (Mauritania/Senegal)|O|-16.8,16.0|export
Tema FSRU|P|0.02,5.62|import
"""
COLOUR = {"operating": "#d9480f", "construction": "#2b8a3e", "proposed": "#7048e8"}
STATUS = {"O": "operating", "C": "construction", "P": "proposed", "planned": "proposed"}

def km(c):
    total = 0
    for (a, b), (x, y) in zip(c, c[1:]):
        p, q = math.radians(b), math.radians(y)
        h = math.sin((q-p)/2)**2 + math.cos(p)*math.cos(q)*math.sin(math.radians(x-a)/2)**2
        total += 12742 * math.asin(math.sqrt(h))
    return round(total, 1)

def feature(kind, coords, **props):
    return {"type": "Feature", "properties": props, "geometry": {"type": kind, "coordinates": coords}}

def fetch(name):
    path = DATA / name
    if not path.exists():
        DATA.mkdir(exist_ok=True)
        tmp = path.with_suffix(".part")
        urllib.request.urlretrieve(URLS[name], tmp)
        tmp.replace(path)
    return path

def load():
    world = json.loads(fetch("countries.geojson").read_text(encoding="utf-8"))["features"]
    countries = [f for f in world if f["properties"]["CONTINENT"] == "Africa"]
    codes = {f["properties"]["ADM0_A3"] for f in countries} | {"SSD", "ESH"}
    pipes = []
    for line in PIPES.strip().splitlines():
        name, s, pts = line.split("|")
        c = [[float(v) for v in p.split(",")] for p in pts.split(";")]
        pipes.append(feature("LineString", c, name=name, status=STATUS[s], length=km(c),
                             provenance="Assumption: approximate route"))
    # domestic Ghana detail from the GH_SAInt build (WAGP is already listed above)
    ghana = HERE / "ghana" / "pipelines.geojson"
    if ghana.exists():
        for f in json.loads(ghana.read_text(encoding="utf-8"))["features"]:
            p = f["properties"]
            if not p["name"].startswith("WAGP"):
                p["status"] = STATUS.get(p["status"], p["status"])
                pipes.append(f)
    lng = []
    for line in LNG.strip().splitlines():
        name, s, pt, role = line.split("|")
        lng.append(feature("Point", [float(v) for v in pt.split(",")], name=name,
                           status=STATUS[s], role=role))
    with open(fetch("plants.csv"), encoding="utf-8") as fh:
        plants = [feature("Point", [float(r["longitude"]), float(r["latitude"])], name=r["name"],
                          country=r["country_long"], capacity=float(r["capacity_mw"]))
                  for r in csv.DictReader(fh) if r["country"] in codes and r["primary_fuel"] == "Gas"]
    return countries, {"pipelines": pipes, "lngs": lng, "powerplants": plants}

def export(layers):
    out = HERE / "output"
    out.mkdir(exist_ok=True)
    for name, feats in layers.items():
        (out / f"{name}.geojson").write_text(json.dumps(
            {"type": "FeatureCollection", "features": feats}), encoding="utf-8")
    return out

def gui(countries, layers):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    root = tk.Tk(); root.title("Africa gas network v0"); root.geometry("1100x800")
    side = ttk.Frame(root, padding=8); side.pack(side="left", fill="y")
    cv = tk.Canvas(root, bg="#d7ecf7", highlightthickness=0); cv.pack(fill="both", expand=True)
    info = tk.StringVar(value="Scroll to zoom, drag to pan,\nclick an item for details.")
    show = {k: tk.BooleanVar(value=True) for k in
            ("operating", "construction", "proposed", "lngs", "powerplants")}
    view = {"s": 8.0, "x": 260.0, "y": 340.0, "drag": None, "moved": False}
    def xy(lon, lat): return view["x"] + lon*view["s"], view["y"] - lat*view["s"]
    def flat(c): return [v for p in c for v in xy(p[0], p[1])]
    def pick(item, p):
        text = "\n".join(f"{k}: {v}" for k, v in p.items() if v not in (None, ""))
        cv.tag_bind(item, "<ButtonRelease-1>", lambda e: view["moved"] or info.set(text))
    def draw():
        cv.delete("all")
        for f in countries:
            g = f["geometry"]
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            for poly in polys:
                item = cv.create_polygon(flat(poly[0]), fill="#f4f1e6", outline="#999")
                pick(item, {"country": f["properties"]["ADMIN"]})
        for f in layers["pipelines"]:
            p, g = f["properties"], f["geometry"]
            status = p.get("status", "operating")
            if status in show and not show[status].get():
                continue
            parts = g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]
            for c in parts:
                pick(cv.create_line(flat(c), fill=COLOUR.get(status, "#555"), width=3,
                                    dash=() if status == "operating" else (6, 4)), p)
        if show["powerplants"].get():
            for f in layers["powerplants"]:
                x, y = xy(*f["geometry"]["coordinates"])
                r = 2 + math.sqrt(f["properties"]["capacity"]) / 12
                pick(cv.create_oval(x-r, y-r, x+r, y+r, fill="#1c7ed6", outline="white"), f["properties"])
        if show["lngs"].get():
            for f in layers["lngs"]:
                x, y = xy(*f["geometry"]["coordinates"])
                pick(cv.create_polygon(x, y-8, x+7, y+5, x-7, y+5, fill="#f59f00", outline="black"),
                     f["properties"])
    def zoom(e):
        up = e.num == 4 or e.delta > 0
        k = 1.25 if up else 0.8
        if not 3 <= view["s"]*k <= 400: return
        view.update(s=view["s"]*k, x=e.x-(e.x-view["x"])*k, y=e.y-(e.y-view["y"])*k); draw()
    def press(e): view.update(drag=(e.x, e.y), moved=False)
    def drag(e):
        dx, dy = e.x-view["drag"][0], e.y-view["drag"][1]
        cv.move("all", dx, dy)
        view.update(x=view["x"]+dx, y=view["y"]+dy, drag=(e.x, e.y), moved=True)
    def add_file():
        path = filedialog.askopenfilename(filetypes=[("GeoJSON lines", "*.geojson *.json")])
        if not path: return
        try:
            feats = json.loads(Path(path).read_text(encoding="utf-8"))["features"]
            new = [f for f in feats if (f.get("geometry") or {}).get("type", "").endswith("LineString")]
            for f in new:
                p = f["properties"] = f.get("properties") or {}
                s = str(p.get("status", "operating")).lower()
                p["status"] = STATUS.get(s, s)
            layers["pipelines"] += new; draw(); info.set(f"Added {len(new)} lines")
        except Exception as err:
            messagebox.showerror("Could not load", str(err))
    ttk.Label(side, text="Layers").pack(anchor="w")
    for key, var in show.items():
        label = {"lngs": "LNG terminals", "powerplants": "Gas power plants"}.get(key, key.title() + " pipelines")
        ttk.Checkbutton(side, text=label, variable=var, command=draw).pack(anchor="w")
    ttk.Button(side, text="Add pipeline GeoJSON", command=add_file).pack(fill="x", pady=4)
    ttk.Button(side, text="Export GeoJSON",
               command=lambda: info.set(f"Written to {export(layers)}")).pack(fill="x")
    ttk.Label(side, textvariable=info, wraplength=220, width=32).pack(anchor="w", pady=10)
    cv.bind("<MouseWheel>", zoom); cv.bind("<Button-4>", zoom); cv.bind("<Button-5>", zoom)
    cv.bind("<ButtonPress-1>", press); cv.bind("<B1-Motion>", drag)
    draw(); root.mainloop()

if __name__ == "__main__":
    try:
        countries, layers = load()
    except OSError as err:
        sys.exit(f"Could not load data (first run needs internet): {err}")
    print({k: len(v) for k, v in layers.items()})
    if "--export" in sys.argv:
        print("written to", export(layers))
    else:
        gui(countries, layers)
