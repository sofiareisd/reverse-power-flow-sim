# PowerWorld validation

Data to rebuild the base case (12 houses with 6 kWp each) in PowerWorld at 14:00 on the sunny July day, which is the hour with the highest voltage. The idea is to compare the bus voltages with the pandapower results.

Use a system base of 1 MVA. With 100 MVA the cable impedances become very large in pu.

## Buses

- Bus 1: MV grid, 20 kV, slack at 1.02 pu
- Bus 2: Trafo LV, 0.4 kV
- Buses 3 to 14: Home 1 to Home 12, 0.4 kV

If the licence has a bus limit, remove bus 1 and the transformer and use Trafo LV as slack at 1.0226 pu.

## Transformer (bus 1 to bus 2)

250 kVA, 20/0.4 kV, vk = 6 %, vkr = 1.44 %.
In pu on 1 MVA: R = 0.0576, X = 0.2330.

## Cables

12 equal sections (Trafo LV to Home 1, Home 1 to Home 2, and so on), NAYY 4x50, 40 m each.
In pu on 1 MVA: R = 0.1605, X = 0.0208, B = 0. Rating 0.098 MVA (142 A).

## Loads and PV at 14:00

Every house has a PV generator of 0.004848 MW with Q = 0 (turn voltage control off, otherwise PowerWorld fixes the bus voltage).

| House | Load P (MW) | Load Q (Mvar) |
|---|---|---|
| Home 1 | 0.000366 | 0.000073 |
| Home 2 | 0.000286 | 0.000057 |
| Home 3 | 0.000424 | 0.000085 |
| Home 4 | 0.000319 | 0.000064 |
| Home 5 | 0.000400 | 0.000080 |
| Home 6 | 0.000363 | 0.000073 |
| Home 7 | 0.000261 | 0.000052 |
| Home 8 | 0.000372 | 0.000074 |
| Home 9 | 0.000316 | 0.000063 |
| Home 10 | 0.000321 | 0.000064 |
| Home 11 | 0.000354 | 0.000071 |
| Home 12 | 0.000315 | 0.000063 |

## pandapower results

| Bus | Voltage (pu) |
|---|---|
| MV grid | 1.0200 |
| Trafo LV | 1.0226 |
| Home 1 | 1.0308 |
| Home 2 | 1.0383 |
| Home 3 | 1.0450 |
| Home 4 | 1.0511 |
| Home 5 | 1.0565 |
| Home 6 | 1.0613 |
| Home 7 | 1.0653 |
| Home 8 | 1.0687 |
| Home 9 | 1.0714 |
| Home 10 | 1.0734 |
| Home 11 | 1.0748 |
| Home 12 | 1.0754 |

Power at the transformer: -52.2 kW (negative means power going back to the MV grid).

The PowerWorld comparison will be added here.
