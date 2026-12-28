"""Build a Ghana gas network (OpenGasGrid layer schema) + SAInt-ready shapefiles.
Run: python build_ghana.py   (needs geopandas, pyproj, shapely, networkx, matplotlib)
Coordinates are hand-placed APPROXIMATIONS. Edit the tables below and re-run."""
from pathlib import Path
import geopandas as gpd, pandas as pd, networkx as nx, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pyproj import Geod
from shapely.geometry import LineString, Point

OUT = Path(__file__).parent / "output"
GEOD = Geod(ellps="WGS84")
PURC = "https://www.purc.com.gh/attachment/554044-20250902090942.pdf"
GENSER = "https://genserenergy.com/natural-gas-pipelines/"
WAGP = "https://en.wikipedia.org/wiki/West_African_Gas_Pipeline"

# ---- nodes: key: (lon, lat)
N = {
 "JUBILEE_TEN": (-2.90, 4.55), "ATUABO": (-2.52, 4.98), "SANZULE": (-2.43, 4.96),
 "ESIAMA": (-2.35, 4.94), "ABOADZE": (-1.66, 4.97), "SEKONDI": (-1.71, 4.94),
 "PRESTEA": (-2.14, 5.43), "TARKWA": (-1.99, 5.30), "DAMANG": (-1.86, 5.52),
 "KUMASI": (-1.53, 6.70), "GYEGYETRESO": (-1.95, 5.95), "TEMA": (0.02, 5.66), "KPONE": (0.06, 5.69),
 "WAGP_EAST": (1.22, 5.95), "PAGA": (-1.11, 10.99),
}
# ---- pipelines: name, from, to, DN_mm, length_km (None = from geometry), upper_bar,
#      year, status, source, via-points, note
P = [
 ("Jubilee/TEN gathering","JUBILEE_TEN","ATUABO",300,58,None,2014,"operating",PURC,[],"raw gas"),
 ("Atuabo-Esiama","ATUABO","ESIAMA",500,None,80,2014,"operating",PURC,[],"part of 111 km main; split assumed"),
 ("Esiama-Aboadze","ESIAMA","ABOADZE",500,None,80,2014,"operating",PURC,[(-2.0,4.90)],"part of 111 km main; split assumed"),
 ("Sankofa ORF tie-in","SANZULE","ESIAMA",500,None,80,2018,"operating","",[],"ASSUMED size and route"),
 ("Aboadze-Sekondi","ABOADZE","SEKONDI",500,10,80,2019,"operating",PURC,[],"Karpower supply; filing also lists 8 km"),
 ("Esiama-Prestea","ESIAMA","PRESTEA",500,75,80,2017,"operating",PURC,[],""),
 ("Genser Prestea-Tarkwa","PRESTEA","TARKWA",300,45,None,2019,"operating",GENSER,[],"BP01"),
 ("Genser Tarkwa-Damang","TARKWA","DAMANG",300,35,None,2021,"operating",GENSER,[],"BP01"),
 ("Genser Prestea-Gyegyetreso","PRESTEA","GYEGYETRESO",300,None,None,2021,"operating",GENSER,[],"ASSUMED diameter; node position uncertain"),
 ("Genser Gyegyetreso-Kumasi","GYEGYETRESO","KUMASI",600,105,None,2024,"operating",GENSER,[],"PURC filing says 20in/85 km from Dawusaso: CONFIRM"),
 ("WAGP Nigeria-Tema","WAGP_EAST","TEMA",500,None,None,2008,"operating",WAGP,[(0.6,5.70)],"Ghana part only, approx route"),
 ("WAGP Tema-Takoradi","TEMA","ABOADZE",500,None,None,2010,"operating",WAGP,[(-0.3,5.35),(-1.0,5.0)],"reverse flow used west to east"),
 ("Takoradi-Tema onshore","ABOADZE","TEMA",500,278,None,9999,"planned",PURC,[(-1.25,5.20),(-0.4,5.65)],""),
 ("Tema-Kumasi","TEMA","KUMASI",500,227,100,9999,"planned",PURC,[(-0.55,6.20),(-1.17,6.62)],"350 MMscfd design"),
 ("Kumasi-Paga","KUMASI","PAGA",500,510,None,9999,"planned",PURC,[(-1.9,7.9),(-1.0,9.4)],""),
 ("Tema-Kpone","TEMA","KPONE",500,None,None,2010,"operating","",[],"ASSUMED local Tema HP link"),
]
# ---- power plants: name, node, dependable MW (None = unknown), note
PP = [
 ("TAPCO","ABOADZE",330,""),("TICO","ABOADZE",340,""),("Amandi","ABOADZE",210,""),
 ("Karpowership","SEKONDI",470,""),("Sunon Asogli","KPONE",560,""),("Cenpower","KPONE",360,""),
 ("KTPP","KPONE",220,""),("TT1PP","TEMA",110,""),("TT2PP","TEMA",87,""),
 ("AKSA (Tema listing)","TEMA",370,"check: relocation to Kumasi"),
 ("Anwomaso Thermal","KUMASI",250,""),("AKSA Anwomaso","KUMASI",None,"online Dec 2025"),
 ("CENIT Anwomaso","KUMASI",110,"relocated unit; check 2026 status"),
]
SUPPLY = [  # name, node, 2024 average MMscf/d (PURC filing)
 ("Jubilee/TEN (lean, after Atuabo GPP)","ATUABO",85.67),
 ("Sankofa (Sanzule ORF)","SANZULE",223.48),
 ("N-Gas via WAGP","WAGP_EAST",72.20),
]

def build():
    ids = {k: f"N_{i}" for i, k in enumerate(N, 1)}
    pipes = []
    for i,(name,a,b,dn,L,pu,yr,status,src,via,note) in enumerate(P,1):
        g = LineString([N[a], *via, N[b]])
        geo_km = GEOD.geometry_length(g)/1000
        pipes.append(dict(id=f"PL_{i}", node_start=ids[a], node_end=ids[b], name=name,
            size="L" if dn >= 500 else "M", diameter=dn, length=round(L or geo_km,1),
            geom_km=round(geo_km,1), pressure_upper=pu, year_start=yr, year_end=9999,
            status=status, element_provenance="Pipeline Research" if src else "Assumption",
            length_provenance="reported" if L else "approx geometry",
            source_url_1=src, note=note, geometry=g))
    pipes = gpd.GeoDataFrame(pipes, crs=4326)
    nodes = gpd.GeoDataFrame([dict(id=ids[k], name=k, country="GH", geometry=Point(v))
                              for k,v in N.items()], crs=4326)
    plants = gpd.GeoDataFrame([dict(id=f"PP_{i}", node=ids[n], node_name=n, name=nm,
                capacity=mw, note=note, geometry=Point(N[n]))
                for i,(nm,n,mw,note) in enumerate(PP,1)], crs=4326)
    prod = gpd.GeoDataFrame([dict(id=f"PR_{i}", node=ids[n], name=nm, mmscfd24=q,
                geometry=Point(N[n])) for i,(nm,n,q) in enumerate(SUPPLY,1)], crs=4326)
    lng = gpd.GeoDataFrame([dict(id="LN_1", node=ids["TEMA"], name="Tema LNG (FSRU)",
                status="not yet operating", mmscfd=250, geometry=Point(N["TEMA"]))], crs=4326)
    comp = gpd.GeoDataFrame([dict(id="CS_1", node=ids["ATUABO"], name="Anokyi compressor",
                note="in asset list; confirm in service", geometry=Point(N["ATUABO"]))], crs=4326)
    return dict(nodes=nodes, pipelines=pipes, powerplants=plants, productions=prod,
                lngs=lng, compressorstations=comp)

def check(L):
    op = L["pipelines"].query("status=='operating'")
    G = nx.Graph(list(zip(op.node_start, op.node_end)))
    assert nx.is_connected(G), "operating network is split"
    for layer in ("powerplants","productions"):
        assert set(L[layer].node) <= set(G.nodes), f"{layer} on unconnected node"
    print(f"operating: {len(op)} pipes, {op['length'].sum():.0f} km, connected")
    print(f"2024 supply: {sum(s[2] for s in SUPPLY):.1f} MMscf/d")
    off = op[(op.length_provenance=="reported") & ((op.geom_km/op["length"]-1).abs()>0.2)]
    print("geometry differs >20% from reported length:\n",
          off[["name","length","geom_km"]].to_string(index=False))

def export(L):
    (OUT/"geojson").mkdir(parents=True, exist_ok=True); (OUT/"saint_shp").mkdir(exist_ok=True)
    short = {"element_provenance":"provenance","length_provenance":"len_prov",
             "pressure_upper":"p_upper","source_url_1":"source","compressorstations":""}
    for name, g in L.items():
        g.to_file(OUT/"geojson"/f"{name}.geojson", driver="GeoJSON")
        # shapefile: UTM 30N metres; planned lines kept separate
        parts = ({f"pipelines_{s}": g[g.status==s] for s in ("operating","planned")}
                 if name=="pipelines" else {name:g})
        for n, x in parts.items():
            x.rename(columns=short).to_crs(32630).to_file(OUT/"saint_shp"/f"{n}.shp")
    L["powerplants"].drop(columns="geometry").to_csv(OUT/"gas_power_coupling.csv", index=False)
    fig, ax = plt.subplots(figsize=(9,11))
    for s, style in (("operating","-"),("planned","--")):
        L["pipelines"].query("status==@s").plot(ax=ax, linestyle=style,
            color="C0" if s=="operating" else "C1", label=s)
    L["nodes"].plot(ax=ax, color="k", markersize=14)
    for r in L["nodes"].itertuples():
        dy = {"ATUABO":-0.14,"SANZULE":0.08,"ESIAMA":-0.14,"SEKONDI":-0.14,"KPONE":0.1}.get(r.name,0.03)
        ax.annotate(r.name, (r.geometry.x, r.geometry.y+dy), fontsize=8)
    ax.legend(); ax.set_title("Ghana gas network v0 (approximate routes)")
    fig.savefig(OUT/"ghana_gas_map.png", dpi=150, bbox_inches="tight")

if __name__ == "__main__":
    L = build(); check(L); export(L); print("written to", OUT)
