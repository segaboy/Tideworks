# Inside the Turbine pump house

Try the intake switch, then watch the NES indicator. The NES keeps the order
of the switches even while the 3DO is busy with movement and collisions.
Stepping onto the regulator after the third switch starts another CPU's
job. Watch its pressure reading rise, step off early and watch it fall.
The Game Gear spins the impellers faster as the plant comes online.

All four programs are assembled by [turbine_workers.py](../src/turbine_workers.py).
The campaign loads them at boot. They wait for commands during The Sluice
and Relay. Their participation in Turbine can be verified separately from
the number of instructions spent polling.

| Processor and program | What it does | Execution and working memory | Genesis port / worker port |
| --- | --- | --- | --- |
| NES Ricoh 2A03 · `turbine_pumps.bin` | Accepts A, B and C in order. A wakes the sentry. C releases the hunter. | `nes.boot_rom_32k` at $8000 with reset vector, state in `nes.ram_2k` | $400029 / $5000 |
| Atari 7800 6502C · `turbine_regulator.bin` | Adds one unit per grounded tick on the connected plate, bleeds partial pressure elsewhere and holds at 30. The door needs full pressure and two kills. | `atari7800.sram_4k`, program at $0200 | $400051 / $E900 |
| ColecoVision Z80A · `turbine_steam.bin` | Runs a four-second cycle. Ticks 0–29 are safe, 30–44 warn and 45–59 discharge the vents. The ARM applies damage on contact. | `colecovision.ram_1k`, program at $0000 | $400061 / $6000 |
| Game Gear Z80A · `turbine_rotor.bin` | Integrates speed in 32 angular steps. The motor advances by one step before connection, two with all pumps running and three at full pressure. The ST018 projects the rotated blades. | `gamegear.ram_8k`, program at $0000 | $400085 / $6000 |

All addresses in this table are from the custom v10 map. The two Z80A
ports have the same number in separate address spaces. These programs
use existing stock processor models and custom board wiring. No console
firmware or system ROM is involved. Loading the 2A03 also selects its
modeled clock for the NES audio units. The Genesis still writes the score.

## Follow a command

1. [The simulation](../src/sluice_play_sim.c) detects a fresh E press,
   grounding and plate contact. [The ARM60 driver](../src/turbine.c)
   posts four bytes in `genesis.work_ram_64k` at offsets $620–623. The
   regulator and rotor sample the preceding completed pump and pressure
   states so all four commands can travel in parallel.
2. [The 68000 conductor](../src/play_music.py) forwards each changed
   byte to an existing two-way latch. Its last posted bytes live at
   $628–62B. Reading the same port fetches the other end's reply.
3. Every worker records its last request at local RAM $80 and its
   untagged result at $81. The dashboard watches the result byte so
   repeated requests alone cannot masquerade as changing machinery.
4. The conductor copies replies to $624–627. The ARM waits for all four,
   then commits the results to `3do.dram_2m` at $1009C–100AB, as four
   little-endian 32-bit words in table order. The game advances at 15
   simulation steps per modeled second.

Bit 6 marks a valid packet. Bit 7 alternates on every exchange including
restarts. The first tag is $C0 and the next is $40. A zero payload resets
the addressed worker. In normal use the pump payload is 4 plus the
selected switch number (0 for none), the regulator receives 4 with bit
1 for connection and bit 0 for contact, the vents receive 1, and the
rotor receives 4 with bit 1 for full pressure and bit 0 for connection.
Replies retain both tag bits. This is a one-outstanding-request protocol.
It detects an old tag and invalid ranges. It cannot detect every possible
incorrect in-range result.

## Verify the links and break them one at a time

From the game checkout with LLVM and Python available, point the last
argument at a BootHush Windows executable built with the v10 profile.

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
python -B tests/test_workers.py ../boothush/out/idea0002-audit-v6/boothush.exe
```

[The test](../tests/test_workers.py) builds fresh guests, launches only
BootHush and inspects RAM, the trace and the published GPU frame. Each
control changes a single immediate operand through a boot-time overlay.
Player memory is unchanged apart from the usual stage selector.

| Change | Expected effect on the same input |
| --- | --- |
| Clear the NES switch mask | A stays off. The sentry stays inactive and the same pulses score no hits. |
| Make the Atari regulator compare against an unreachable sensor combination | Both enemies fall and all three switches work, but pressure stays at zero and the exit remains locked. |
| Wrap the ColecoVision timer at 45 | The same vent crossing costs zero life instead of 20. |
| Set the Game Gear angular mask to zero | The rotor freezes. The GPU frame hash changes while the other inspected simulation fields agree. |

Each missing program triggers a 20 ms guest-time timeout. Each forced
reset reply of 63 fails the range check. The error word at
`3do.dram_2m:0x10100:4` is 41–44 for timeouts or 45–48 for invalid replies,
in the same table order. In every case the guest stops before committing
any of the four results.

For a manual check append these options to a direct Turbine replay.
Use a short capture and a new evidence directory to retain the trace.

```powershell
--inspect-bank 3do.dram_2m:0x1009c:16 `
--inspect-bank genesis.work_ram_64k:0x620:12 `
--inspect-bank nes.ram_2k:0x80:2 --inspect-bank atari7800.sram_4k:0x80:2 `
--inspect-bank colecovision.ram_1k:0x80:2 --inspect-bank gamegear.ram_8k:0x80:2
```
