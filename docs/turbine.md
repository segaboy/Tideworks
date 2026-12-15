# Turbine

Press **E** on the Relay score card, or start **Play-Turbine.cmd**. Your
goal is to restart the pumps and release the pressure lock on the west
side of the upper gallery. The chart keeps north at the top. A gold
outline marks your next stop.

## A route through the plant

1. Walk east to the **A** dial. Stop when the prompt changes and **tap E**.
   Each pump needs a separate press with both feet on its dial. The intake
   gun wakes up when the first pump starts. Hold **F** on it for four hits,
   or duck behind a column to interrupt its three-second charge.
2. Continue east to **B**, tap **E**, then turn south. Both vent banks run
   on a four-second cycle. Blue gives two seconds to cross, amber gives one
   second of warning and red signals a one-second blast. Wait or jump.
   Each blast costs 20 life if it catches you on the grate.
3. The risers lead to a striped lip. Walk up the first two steps and press
   **Space** while moving to clear the lip. The second vent sits just beyond
   it. The east and west lanes both lead to the upper gallery.
4. Start **C** under the spinning turbine. Turn west immediately. A hunter
   launches from the regulator and closes in for contact damage. Three hits
   disable it. A medkit on the catwalk restores up to 40 life.
5. Stand on the **pressure dial** until the gauge fills. A full charge takes
   two seconds and stays latched. Walking away too soon bleeds off the
   pressure. With both drones down and the gauge full, the shutter opens.
   Walk straight west and press **E** at the exit.

**R** resets the current stage, including the four remote pump-house
controllers. The final score card remembers whether you started at The
Sluice. Release and tap **E** to start another campaign.

## Guest implementation

The [map](../src/turbine_map.py) adds a return tunnel from the southern
catwalk to the western chamber. All three BSP regions may therefore be
visible. The gate blocks only the return tunnel. The intake is independent
of the gate, so this stage bypasses the earlier key pickup and use rules.
The player and hunter still collide with the guest's BSP hull. The hunter
pursues on sight and stays above the impeller lip. It can lose sight of
the player behind a pillar.

The ARM60 loads the five direct-color plates into PS1 VRAM to the right
of the display and replaces the ten indexed texture sheets on entry. The
ST018 rotates two transparent blade assemblies in their wall planes using
the Game Gear's shaft position. The five floor surfaces change tint with
the remote valve, pressure and vent replies. See [the four worker programs](workers.md)
for the protocol, timing and fault tests. The Game Boy also controls the
intake gun. It uses its own alternating request tag so returning to Relay
after an odd number of gun updates cannot reuse an old reply.

| 3DO DRAM offset | Data |
| --- | --- |
| `0x10000` | 47 little-endian 32-bit words. The first 39 retain the Relay layout. |
| `0x1009c` | Pump count, pressure, steam phase, rotor angle index |
| `0x100ac` | Hunter X and Y in 1/256 tile units, remaining hits, flash ticks |
| `0x10100` | Error code, zero during normal play |
| `0x1013c` | Boot selector. Set to `02000000` with a board overlay for Turbine. |
| `0x10140` | Shared render request and response, camera pose and time measurements |
| `0x120000` | Palette and ten indexed texture sheets |
| `0x130000` | Five 64 × 64 BGR555 plates, followed by the tile grid at `0x13a000` |
| `0x13fffc` | BSP byte count followed by the BSP at `0x140000` |

The direct `turbine.json` replay finishes in 242 input polls. The longer
walkthrough spends 317 polls in Turbine. The [recovery test](../tests/test_turbine.py)
also attempts an out-of-sequence valve, holds Use while walking over the
correct one, waits through five gun volleys and restarts into a moving jump.
