# Ghana gas network v0

`python build_ghana.py` rebuilds everything in `output/`.

## SAInt import (not yet tested in SAInt)
1. Gas network > Import > Shapefile. Import `saint_shp/pipelines_operating.shp` FIRST (CRS UTM 30N, metres).
2. In the wizard map diameter (nominal DN, mm), length (km), p_upper (bar).
3. Then add the point layers (supplies, plants, compressor, LNG).
4. Import `pipelines_planned.shp` only for future scenarios.
5. Link plants to the electric network using `gas_power_coupling.csv`.

## Sources
- Ghana Gas tariff proposal 2026-2030 (PURC): https://www.purc.com.gh/attachment/554044-20250902090942.pdf
- Genser pipelines: https://genserenergy.com/natural-gas-pipelines/
- WAGP: https://en.wikipedia.org/wiki/West_African_Gas_Pipeline
- Plant capacities: Energy Commission 2026 Energy Outlook and published plant lists (check each).
- Layer schema follows OpenGasGrid (MIT, IEE-TUGraz); no OpenGasGrid data is used.

## Assumptions, absence of data
- All coordinates and routes are approximate; 
- Pressures: 80 bar on Ghana Gas onshore is from an equipment vendor's 8 MPa rating. Genser and WAGP are blank.
- Sankofa tie-in size/route, Prestea-Gyegyetreso diameter, Tema-Kpone link are assumptions.
- Genser Kumasi line: sources disagree on diameter and length.
- Edikan and Chirano branches are not included.
- No inner diameters, roughness, compressor ratings or heat rates yet.

### Feature network
digitise properly in QGIS.
to be done in SAInt - Energy modelling software