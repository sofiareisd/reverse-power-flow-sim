# PowerWorld validation data (Porto feeder, 14:00 on the clear-sky July day)

Base case: 12 households with 6 kWp PV each, Porto data (PVGIS + E-Redes).
The critical hour is **14:00** on the clear-sky July day (maximum feeder voltage).
The goal is to rebuild this snapshot in PowerWorld Simulator and compare the bus voltages with pandapower.

## 0. Settings
- **System MVA base = 1 MVA** (Options → Power Flow Solution). With 100 MVA, LV cable impedances become very large in pu.
- 50 Hz. The Dyn5 phase shift of the transformer can be ignored; it does not affect voltage magnitudes.

## 1. Network options

**Option A: full network (14 buses)**

| No. | Name | kV | Type |
|---|---|---|---|
| 1 | MV grid | 20 | **Slack, 1.02 pu** |
| 2 | Trafo LV | 0.4 | PQ |
| 3 to 14 | Home 1 … Home 12 | 0.4 | PQ |

**Option B: 13 buses (for bus-limited licences)**

Remove the 20 kV bus and the transformer. The "Trafo LV" bus becomes the **slack bus at
1.0226 pu** (the value computed by pandapower). Household bus voltages are unchanged.

## 2. Transformer (Option A only), bus 1 → 2

| Parameter | Value | pu (1 MVA base) |
|---|---|---|
| Rated power | 250 kVA | |
| Voltages | 20 / 0.4 kV | tap 1.0 |
| vk / vkr | 6 % / 1.44 % | |
| **R** | | **0.0576** |
| **X** | | **0.2330** |

## 3. Cables: 12 identical segments (Trafo LV → Home 1 → … → Home 12)

NAYY 4x50 SE, **40 m** per segment. Z<sub>base</sub> = 0.4² / 1 = 0.16 Ω.

| | Per km | Per segment (40 m) | pu (1 MVA base) |
|---|---|---|---|
| R | 0.642 Ω/km | 0.02568 Ω | **0.1605** |
| X | 0.083 Ω/km | 0.00332 Ω | **0.0208** |
| B | 210 nF/km | 2.6 µS | **0** (negligible) |
| Rating | 142 A | | **0.098 MVA** |

## 4. Loads and PV at 14:00 (MW, Mvar)

Household loads differ slightly (random diversity); all PV systems inject the same power.

| Household | Load P (MW) | Load Q (Mvar) | PV generator P (MW), Q = 0 |
|---|---|---|---|
| Home 1 | 0.000366 | 0.000073 | 0.004848 |
| Home 2 | 0.000286 | 0.000057 | 0.004848 |
| Home 3 | 0.000424 | 0.000085 | 0.004848 |
| Home 4 | 0.000319 | 0.000064 | 0.004848 |
| Home 5 | 0.000400 | 0.000080 | 0.004848 |
| Home 6 | 0.000363 | 0.000073 | 0.004848 |
| Home 7 | 0.000261 | 0.000052 | 0.004848 |
| Home 8 | 0.000372 | 0.000074 | 0.004848 |
| Home 9 | 0.000316 | 0.000063 | 0.004848 |
| Home 10 | 0.000321 | 0.000064 | 0.004848 |
| Home 11 | 0.000354 | 0.000071 | 0.004848 |
| Home 12 | 0.000315 | 0.000063 | 0.004848 |

Model PV units as generators **without voltage control** (AVR off, PQ), otherwise PowerWorld fixes the bus voltage.

## 5. pandapower results for comparison

| Bus | Voltage (pu) | Phase-to-neutral (V) |
|---|---|---|
| MV grid | 1.0200 | – |
| Transformer LV | 1.0226 | 235.2 |
| Home 1 | 1.0308 | 237.1 |
| Home 2 | 1.0383 | 238.8 |
| Home 3 | 1.0450 | 240.4 |
| Home 4 | 1.0511 | 241.8 |
| Home 5 | 1.0565 | 243.0 |
| Home 6 | 1.0613 | 244.1 |
| Home 7 | 1.0653 | 245.0 |
| Home 8 | 1.0687 | 245.8 |
| Home 9 | 1.0714 | 246.4 |
| Home 10 | 1.0734 | 246.9 |
| Home 11 | 1.0748 | 247.2 |
| Home 12 | 1.0754 | 247.4 |

Transformer active power: **-52.2 kW** (negative = reverse power flow towards MV),
transformer loading 20 %.

Differences up to about 0.002 pu are expected (no-load losses and cable capacitance).

## 6. Reporting
Add a screenshot of the PowerWorld one-line diagram and a table comparing pandapower and PowerWorld bus voltages to the README.
