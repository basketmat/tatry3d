# Malý Kežmarský štít: descents to Zelené pleso

`descent_mks.json` holds three lines in the map's local frame (EPSG:3046; x = E − 440200, y = N − 5447500). Every line ends at the hut point from `osm.json` (3067.9, 3607.9; 1550 m DEM). Elevations come from the 1 m lidar DEM.

| id | start | end | length | ↓ / ↑ | seasons | confidence |
|---|---|---|---|---|---|---|
| `mks-huncovske-sedlo` | MKŠ summit (3010.0, 2552.1), **2513 m** | hut, 1550 m | 4.4 km | −1058 / +95 m | summer, winter | **high** |
| `mks-nemecky-rebrik` | Ušaté sedlo / Złota Przełączka (2817.6, 2677.0), **2250 m** | hut, 1550 m | 2.3 km | −743 / +43 m | summer, winter (avalanche-prone) | **medium-high** |
| `mks-sv-hreben` | MKŠ summit, 2513 m | hut, 1550 m | 3.9 km | −1031 / +69 m | summer | **medium** |

## 1. `mks-huncovske-sedlo`: the standard descent (I, 1.5–2 h)

**What the sources say.** This is the descent climbers actually use from the summit, both after the N face (Weberovka, Direttissima and the other full-face routes) and after the NW ridge.
- **tatry.nfo.sk (MKŠ "Zostup 1"):** "trochu ťažký, najpohodlnejší (I)", about 1.5 h. The line runs SW ridge → Horná Kežmarská štrbina → slightly left to Kežmarská priehyba → as for the Kežmarský štít descent to Huncovské sedlo → left down a scree gully into Huncovská kotlina → along the contour to Sedlo pod Svišťovkou → down the red-trail switchbacks to the hut.
- **drytooling.pl (Filar Grosza page):** the same line, "ok. 2 godzin". The MKŠ peak page gives 2.5–3 h, but that figure is for walkers.
- **summitpost:** recommends the Huncovské sedlo routes for descent over the NE ridge.

**How the geometry was built.**
- **Summit → Huncovské sedlo:** OSM GPS-traced climbers' paths 618461986 (summit → just E of Horná Kežmarská štrbina, 2494 m), 903078017 and 618461985 (scree on the E side of Kežmarský štít's SE ridge → Huncovské sedlo, 2316 m DEM).
- **Huncovské sedlo → kotlina traverse:** a least-cost path on the 2 m-resampled DEM. It penalises slopes over ~38° and any climbing. The result drops N from the saddle down the scree trough (~2316 → 2092 m) and then contours at about 2095–2110 m. It joins OSM 618461986 at (3649.8, 2818.8).
- **Traverse → hut:** OSM 618461986 under the S side of the Kežmarská kopa ridge to Nižné sedlo pod Svišťovkou (2005 m), then 903078019 to Sedlo pod Svišťovkou (2012 m). From there the marked red trail (33678381 → 1079040375 → 1102676703/702 → 1079040258/802/807/714 → 897898762) leads to the hut.

**Lidar check.** No segment crosses a cliff. Steepest local readings:
- the red trail's own switchbacks below Sedlo pod Svišťovkou, around (3960–3987, 3333–3381): rock steps under the marked trail;
- 30–37° scree just below Huncovské sedlo.

**Winter.** The same line is used, but the following are avalanche terrain:
- the gully below Huncovské sedlo;
- the slopes of the kotlina;
- above all, the NW-facing switchbacks from Sedlo pod Svišťovkou down to the valley.

The red trail has a winter closure for hikers. The OSM tag says Nov 01–May 31; TANAP's own page should be checked for the exact dates. A bail-out from Huncovské sedlo goes S into Skalnatá dolina (Lievikový kotol → Skalnaté pleso; summitpost, nfo Kežmarský štít). That bail-out is described in `desc` but not drawn, because it doesn't end at Zelené pleso.

**Uncertainty.** The exact gully line from the saddle into the kotlina is my DEM reconstruction, because OSM has no path there. The bowl is open scree, so any line within ~50 m is realistic.

## 2. `mks-nemecky-rebrik`: down Nemecký rebrík after the lower tier (II, ~1 h)

**What the sources say.**
- **tatry.nfo.sk "Zostup 2":** the descent for parties who finish the lower tier and don't go to the summit, a very common way to do Weberovka, Ľavý Y, Poľský kút and the M-routes.
  - Ušatá veža → flat rib → scree to "Kotol 1986" → ledges to the grassy back of the coulisse → notch with chains, 30 m → gorge cutting the Kežmarská kopa wall → scree → path to the red trail by Čierne pleso → hut, about 1 h.
  - Warning: "v zime je rebrík často lavinózny (snehové dosky)".
- **drytooling (Poľský kút):** confirms that parties either walk down N.R. or abseil.
- **miropeto:** the N.R. ski line (35–43°, "lavinózne").

**Why it doesn't start at the summit.** Nobody descends from the summit this way except on skis. miropeto's ski line goes from the summit down the NW face and the Horná Kežmarská štrbina couloir (45–50°) to Ušaté sedlo, which is not a climbers' descent. So the line starts at the top of N.R. (Ušaté sedlo / Złota Przełączka, 2250 m DEM), and climbers join it wherever their route tops out. **The merge step should not snap this line's start to the summit.**

**How the geometry was built.**
- OSM 1455512769 ("Statré turistické a banské lávky", LIDAR-traced): Ušaté sedlo → (2979, 2772), 2121 m. Fetched from Overpass, because it isn't in `osm.json`.
- A 1 m-DEM least-cost link to the top of OSM path 1455512768 at (3064, 2821), 2044 m. This replaces OSM's straight 200 m chord across the ledge.
- OSM 1455512768 (`trail_visibility=horrible`, LIDAR): along the lower N.R. past Kotol 1986 (~1979 m), through the chains notch around (3135–3190, 2820–2885), then down the Kežmarská kopa gorge to (3490, 3168), 1718 m.
- OSM gully 1455512767 to the red trail at (3638.5, 3349.7), 1608 m, then the red trail W past Čierne pleso to the hut.

**Lidar check.** Steep spots fall only where the sources expect them:
- 38–42° scree in the upper N.R.;
- short 60–75° readings at the chains notch and at gorge steps (II terrain, consistent with the description).

**Uncertainty.** OSM's lower N.R. ledge and gorge are LIDAR interpretations by a mapper, and they fit the nfo text well. The chains notch location is inferred from where the path zig-zags at the coulisse.

**Not drawn: abseil lines.** These are route-specific, and I found no reliable anchor positions:
- Ľavý Y chain line, then pegs (drytooling Škótska anabáza);
- the line next to Poľský kút, 2×60 m, last abseil "na styk" with little snow (drytooling).

They are mentioned in `desc`, and `routes.json` already lists them per route.

## 3. `mks-sv-hreben`: NE ridge over Kežmarská kopa (I–II, ~1.5 h; summer only)

**What the sources say.**
- **pl.wikipedia:** lists the NE ridge from Rakuska Przełęcz as one of the two most convenient routes to the summit.
- **summitpost ("Kežmarský štít via Malý Kežmarský"):** describes it as an ascent:
  - ridge or faint paths on its Huncovská side → Kežmarská kopa → Nižná Kežmarská štrbina, where the ridge narrows;
  - crux: a steep cracked slab, about 10 m;
  - then a blocky walk to the summit.
  - The author would not downclimb the slab unroped and recommends Huncovské sedlo for the descent.
- **OSM 618461986** is a GPS trace of exactly this line (`sac_scale=difficult_alpine_hiking`).

**Lidar check.**
- The trace sits on, or within ~15 m of, the crest from the summit to Kežmarská kopa (2234 m DEM).
- The steepest segment, (3299, 2655) → (3318, 2656), drops 31 m over 19 m. That is the slab above the štrbina (2233 m), as described.
- From there the line follows the shared traverse to the Svišťovka saddles and the red trail, the same as line 1.

**Why medium confidence.** It is a real and mapped line, but neither nfo nor drytooling lists it as the climbers' descent. In winter the ridge is corniced and exposed. I included it because it is the shortest way to Sedlo pod Svišťovkou and appears on the map anyway. The main session can drop it if it wants only the canonical descents.

## Options I checked and rejected for Zelené pleso

- **Via Kežmarská štrbina / Medené lávky into Veľká Zmrzlá dolina** (Medená kotlina → Fľaša threshold): this is a ski line (miropeto, S6-). It is exposed on the lávky, and no climbing source gives it as a descent from MKŠ. Not drawn.
- **Via Kežmarský štít's normal route into Skalnatá dolina:** it ends at Skalnaté pleso, not at Zelené pleso. It is mentioned only as the winter bail-out in line 1.
- **Dolná Kežmarská štrbina gully / "Kežmarský rebrík" down to Kotol 1986** (nfo route #48, "Dolná Kežmarská štrbina (II) 0,45 h"): this is listed as an ascent, and I found no description of it as a descent. Not drawn.

## Sources

- tatry.nfo.sk: MKŠ description and descents (https://tatry.nfo.sk/tlacsteny.php?kod=02950301), the central wall (https://tatry.nfo.sk/stenadb.php?kod=10720356) and the Kežmarský štít descent (https://tatry.nfo.sk/tlacsteny.php?kod=02940724).
- drytooling.pl:
  - topo 6824 (Filar Grosza): descent via Huncowska Przełęcz, ~2 h;
  - topo 44 (Polski Kut): abseils, or walk down N.R.;
  - topo 2589 (Škótska anabáza): Ľavý Y abseil chain;
  - topo 7726 (Żuławski);
  - peak page 6515.
- miropeto.sk ski descents (N.R. line, Medené lávky).
- summitpost 167680 and 167678.
- pl.wikipedia "Mały Kieżmarski Szczyt".
- OSM ways 618461984/5/6, 903078017/18/19, 1455512766–70 and the red-trail ways (Overpass, 2026-12-04).
