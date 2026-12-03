# Bushfire Spread Explorer

**Summary**
- A single self-contained `index.html` (plain JavaScript and canvas, no dependencies or build step). It simulates bushfire spread over an editable 200×200 grid of 10 m cells.
- Rate of spread (ROS) comes from Australian empirical models: CSIRO grassland (Cheney et al. 1998) and Vesta dry eucalypt forest (Gould et al. 2007). Both are modified by:
  - local wind;
  - fuel load and moisture;
  - slope (McArthur);
  - elliptical fire shape (Alexander 1985).
- The fire front is propagated with a **level-set method** (as in CSIRO Spark). The plan originally said minimum travel time (MTT); see [Why a level set](#why-a-level-set-not-minimum-travel-time).
- You can edit:
  - inflow wind speed and direction;
  - substrate (grass, woodland, road, water, bare ground);
  - fuel load and moisture;
  - topography, with a maximum-gradient constraint;
  - ignition points.

  Editing uses brushes or exact values on single cells or rectangular selections.
- Fire–wind feedback is selectable:
  - **implicit** (default): no extra coupling;
  - **indraft**: local inflow toward burning cells;
  - **plume-driven**: a qualitative, large-scale entrainment sink.
- Run it by opening `index.html` in a browser, or with `python3 -m http.server`.
- Built-in self-tests: open `index.html?test=1`. There are 13 tests and all pass.
- This is an educational tool, **not** an operational fire-behaviour prediction system.

---

## Using the app

| Mode (key) | What it does |
|---|---|
| Paint (1) | Circular brush (radius 0–15 cells; hard, soft or Gaussian edge; `[` `]` resize). Actions: set substrate, add/remove fuel, dry/wet, set fuel = X, set moisture = X. Hold to repeat. |
| Terrain (2) | Raise, lower, smooth, or flatten to the level at stroke start. The maximum-slope slider (5–45°) lifts or lowers neighbouring ground so no slope exceeds the limit. |
| Select (3) | Click a cell or drag a rectangle (shift = add, alt = subtract). The inspector edits exact values: set, scale ×, or add, for substrate, fuel, moisture and elevation. |
| Ignite (4) | Toggle ignition markers. They light on **Start**, or immediately if the fire is already running. Unburnable cells are rejected with a reason. |
| Inspect (5) | Read-only cell information. |

- **Wind:** drag the compass, which sets the direction the wind blows *from*, and set the speed with the slider (0–80 km/h, open 10 m wind at the boundary).
- **Layers:** substrate (with hillshade), elevation, slope, fuel, moisture, wind speed, ROS, intensity, maximum intensity, arrival time.
- **Other controls:** Start/Pause (space), Step (+10 s), Reset fire (keeps the landscape), undo/redo (ctrl+z / ctrl+y, 20 levels), seeded landscape regeneration, and clear to flat grass.
- **Edit locking:** burning and burnt cells cannot be edited.

---

## Model details

### Substrate defaults

| | grass | woodland | road | water | bare |
|---|---|---|---|---|---|
| ROS model | CSIRO grass | Vesta | – | – | CSIRO grass (if fuel added) |
| Fuel load (kg/m²) | 0.45 | 1.25 | 0 | 0 | 0 |
| Moisture (%) | 6 | 8 | – | 100 | 5 |
| Moisture of extinction (%) | 24 | 25 | – | – | 24 |
| Heat content (kJ/kg) | 18 600 | 18 600 | – | – | 18 600 |
| Flaming residence time (s) | 7 | 45 | – | – | 7 |
| Fraction consumed | 0.95 | 0.90 | – | – | 0.95 |
| Wind reduction factor | 1.0 | 0.35 | 1.0 | 1.0 | 1.0 |

Each cell's ROS is divided by a seeded heterogeneity factor of 1 ± 0.1. This breaks up perfectly symmetric fronts.

### Head rate of spread

**Grassland: CSIRO model (Cheney, Gould & Catchpole 1998)**, with U the 10 m wind in km/h.
- Spread rate:
  - U < 5: R = c₀ + c₁U;
  - U ≥ 5: R = a + b(U − 5)^0.844 km/h.
- Fuel load: the coefficients are interpolated between the eaten-out, grazed and natural pasture sets, anchored at 0.15, 0.30 and 0.45 kg/m². They are clamped above 0.45. Below 0.15 the spread rate tapers linearly to zero at the minimum fuel load.
- Moisture: φ_M = exp(−0.108 M) for M < 12 %. Above that it falls linearly to 0 at the extinction moisture.
- Curing: φ_C defaults to 100 %, adjustable.

**Woodland: Vesta / Dry Eucalypt Forest Fire Model (Gould et al. 2007; Cheney et al. 2012)**
- Spread rate: R = 30 + K_f (U − 5)^0.8576 m/h for U > 5 km/h, with K_f = 68.5. Below 5 km/h, R = 30 m/h.
- Moisture: φ_M = 18.35 M^−1.495 for M ≤ 20 %, tapering to 0 at 25 %.
- Fuel load: factor (w/1.25)^0.64 **[ASSUMPTION]**.
- U is the open 10 m wind, as in Vesta.

### Fire shape
- Length-to-breadth ratio (Alexander 1985): LB = min(8, 1 + 0.0012 U^2.154).
- Eccentricity: e = √(1 − 1/LB²).
- The fire is an ellipse with the ignition point at its rear focus. Spread in direction θ from the head is R(θ) = R_head (1 − e)/(1 − e cos θ).
- The level set needs the speed normal to the front. This is the ellipse's support function in the normal direction, so a point ignition grows into the correct ellipse.

### Slope (McArthur 1967; Noble et al. 1980)
- Upslope: φ_slope = exp(0.069 θ), with θ the slope in degrees along the spread direction. This doubles the ROS every 10°.
  - Capped at θ = 25° (×5.6) **[ASSUMPTION]**.
  - Floored at 0.5 downslope, following Sullivan et al. (2014), who found downslope reduction weaker than McArthur's rule **[ASSUMPTION]**.
- The factor multiplies the wind-driven ROS. It is not added to the wind as a vector: adding it would make slope negligible in strong wind.
- Spread is measured along the surface, so the horizontal-plane speed is multiplied by cos(slope).
- Known side effect: spread directly across a 15° slope runs at about 0.67× the flat rate. In the normal-speed formulation, slope acts on the front normal.

### Local wind field
- **Wind direction:** uniform, from the boundary.
- **Canopy reduction:** the speed factor relaxes toward each cell's wind reduction factor. The e-folding distance is 40 m going into woodland and 150 m recovering in its lee. It is solved with in-place sweeps ordered upwind.
- **Effective wind:** u10_effective = U · min(1, factor/own_reduction) · terrain. Dividing by the cell's own reduction stops Vesta's open-wind input being reduced twice.
- **Terrain factor** (toggle):
  - Ridge speed-up: 1 + 2·TPI/200 m (Jackson & Hunt 1975 scaling). TPI, the topographic position index, is h minus the mean elevation within 200 m, computed with a summed-area table.
  - Lee shelter: ramps 1 → 0.5 for lee slopes of 10–20° **[ASSUMPTION]**.
  - Clamped to 0.4–1.8.
- **Not modelled:** valley channelling and vorticity-driven lateral spread.

### Fire–wind feedback (radio buttons)
The perturbation is refreshed every 10 s of simulated time.

- **Implicit (default):** the wind is not changed. Any coupling is whatever is built into the empirical ROS fits.
- **Indraft:** Δv(x) = c_in Σ_b (I_b/10⁴)(x_b − x)/|x_b − x|², summed over burning cells within 100 m.
  - c_in = 5 m²/s **[ASSUMPTION]**.
  - |Δv| ≤ 0.3·max(U, 3).
  - The component opposing the ambient wind is removed, so the head fire is not slowed twice.
- **Plume-driven (qualitative):** burning cells are grouped into 10×10-cell blocks with heat release Q_b = Σ I·cell size. Each block acts as a sink with inflow u_in = C (Q_b/Q_ref)^{1/3} e^{−r/L}.
  - L = 200 m · (Q_b/Q_ref)^{1/3}.
  - Q_ref = 10⁶ kW, C = 3 m/s **[ASSUMPTION]**.
  - |Δv| ≤ 0.5U + 3.
  - The field is upsampled bilinearly to the grid.

With no fire burning, all three modes give the same wind field (tested).

### Propagation: level set
- φ is the signed distance to the fire front, negative inside the fire.
- It is advanced with ∂φ/∂t + F(x, n)|∇φ| = 0, where F is the slope-adjusted elliptical normal speed above.
- Numerics:
  - ENO2 spatial differences with Heun (RK2) time stepping.
  - An upwind (Godunov-like) choice that takes the largest H over the upwind candidates, so merging fronts and spot-fire islands close cleanly.
  - Fire parameters are taken from the nearest front cell. This prevents a fast fuel's front from being stalled by a slow neighbour's speed, which caused holes and fingers.
  - Redistancing (Russo–Smereka) runs every 2 cells of front travel, with 2 iterations.
  - Narrow band of ±4 cells; an active bounding box restricts the work.
- Arrival times are interpolated from the zero crossing.
- The ROS stored at arrival is 1/|∇T|, from the arrival-time field. This avoids axis-aligned streak artefacts.
- Time step: dt = min(frame budget, 10 s, 0.5 · cell / max ROS). At most 40 steps per frame; time scale 10×–600×.

#### Why a level set, not minimum travel time
- The plan used minimum travel time on a 16-neighbour stencil.
- Hull analysis showed that fixed stencil directions distort strongly elongated ellipses. Head-speed errors reach about 78 % at 60 km/h, and the self-test measured 11 % at off-axis wind directions.
- The level set has no preferred directions. Head speed is within 1 % at every tested wind direction.

### Burning, intensity and spotting
- **Burn duration:** min(1800 s, cell/ROS) + residence · max(1, w/w_default). Fuel is consumed linearly over this time.
- **Byram intensity:** I = H · w_consumed · R (kW/m).
- **Spotting** (toggle), from woodland only, when I ≥ 3000 kW/m and U ≥ 10 km/h:
  - The ember lands downwind at ±10°.
  - The distance is log-normal, with median 50 m · U/10 and σ = 0.8 **[ASSUMPTION]**.
  - It ignites with probability 1/(1 + e^{0.5(M − 10)}).
  - Embers can cross roads and creeks.

### Topography editor: maximum-slope constraint
`enforce_max_slope` propagates outward from the edited cells over 8 neighbours using a queue. The allowed height difference is dh_max = tan(max slope) × distance.
- When raising, a neighbour more than dh_max below a cell is lifted to that limit.
- When lowering, the rule is mirrored.
- Smoothing and flattening run both passes.
- Every update moves heights in one direction only, so the process always terminates. Water cells are left unconstrained.

---

## Self-tests (`index.html?test=1`)

| Test | Result |
|---|---|
| Grass / woodland head ROS at 30 km/h, M = 5 % | 8.20 / 1.84 km/h |
| No moisture extinction leak | pass |
| No-wind circle anisotropy | 0.27 % |
| 30 km/h head speed (expected 8.20) | 8.18 km/h |
| Length-to-breadth (expected 2.82) | 2.78 |
| Rotated wind (270° / 300° / 337.5°) | 8.14 / 8.03 / 8.04 km/h |
| CFL 0.25 vs 0.5, arrival time at head / flank / back | 0.14 / 0.16 / 0.64 % |
| One-cell diagonal road holds (spotting off) | pass |
| 15° slope, upslope : downslope ROS | 5.58 (theory 5.6) |
| Maximum-slope editor, worst excess | 1.2e-5 m |
| Wind factor inside forest / 450 m downstream | 0.350 / 0.970 |
| Feedback is zero with no fire; indraft points inward | pass |

## Limitations
- Empirical ROS models fitted to particular fuel types. Woodland fuel-load scaling, the slope cap, terrain wind and both active feedback modes include assumed parameters (marked **[ASSUMPTION]** above).
- Surface fire only. Crowning, vorticity-driven lateral spread, pyroconvection and fuel moisture that varies through the day are not modelled.
- Cross-slope spread is slower than on flat ground (about 0.67× at 15°).
- A few isolated unburnt specks can remain where fronts meet at grid scale.
- Performance: large time scales are limited to 40 solver steps per frame, so fast grass fires may run slower than the chosen time scale.

## References
- Alexander, M.E. (1985). Estimating the length-to-breadth ratio of elliptical forest fire patterns. *Proc. 8th Conf. Fire and Forest Meteorology*.
- Cheney, N.P., Gould, J.S. & Catchpole, W.R. (1998). Prediction of fire spread in grasslands. *Int. J. Wildland Fire* 8, 1–13.
- Gould, J.S. et al. (2007). *Project Vesta: Fire in Dry Eucalypt Forest*. CSIRO / Ensis.
- Cheney, N.P. et al. (2012). Predicting fire behaviour in dry eucalypt forest in southern Australia. *Forest Ecol. Manag.* 280, 120–131.
- McArthur, A.G. (1967). *Fire behaviour in eucalypt forests*. Forestry and Timber Bureau Leaflet 107.
- Noble, I.R., Bary, G.A.V. & Gill, A.M. (1980). McArthur's fire-danger meters expressed as equations. *Aust. J. Ecol.* 5, 201–203.
- Sullivan, A.L., Sharples, J.J., Matthews, S. & Plucinski, M.P. (2014). A downslope fire spread correction factor based on landscape-scale fire behaviour. *Env. Modelling & Software* 62, 153–163.
- Jackson, P.S. & Hunt, J.C.R. (1975). Turbulent wind flow over a low hill. *Q. J. R. Meteorol. Soc.* 101, 929–955.
- Richards, G.D. (1990). An elliptical growth model of forest fire fronts. *Int. J. Numer. Meth. Eng.* 30, 1163–1179.
- Russo, G. & Smereka, P. (2000). A remark on computing distance functions. *J. Comput. Phys.* 163, 51–67.
- Byram, G.M. (1959). Combustion of forest fuels. In *Forest Fire: Control and Use*, McGraw-Hill.
