# Tideworks source and artwork credits

The independent Tideworks guest started from BootHush commit `25c16a4`
on December 15, 2026. This project uses selected algorithms from id
Software's [Quake source release](https://github.com/id-Software/Quake/tree/bf4ac424ce754894ac8f1dae6a3981954bc9852d).
It contains no commercial game data, PAKs, maps, textures, sounds or
console firmware. BootHush runs as a separate emulator.

## WinQuake source license

Pinned revision `bf4ac424ce754894ac8f1dae6a3981954bc9852d`.
The original source headers grant GPL-2.0-or-later. Tideworks uses
the version 2 option and distributes the game under
[GPL-2.0-only](../COPYING). The following is the original notice,
including the historical mailing address.

```text
Copyright (C) 1996-1997 Id Software, Inc.

This program is free software; you can redistribute it and/or
modify it under the terms of the GNU General Public License
as published by the Free Software Foundation; either version 2
of the License, or (at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program; if not, write to the Free Software
Foundation, Inc., 59 Temple Place - Suite 330, Boston, MA  02111-1307, USA.
```

## Visibility worker

The December 14, 2026 port in [pvs_worker.c](pvs_worker.c) and
[pvs_worker.h](pvs_worker.h) adapts the following functions.

* `WinQuake/model.c`, lines 115–160, supplies `Mod_DecompressVis` and
  `Mod_LeafPVS`.
* `WinQuake/r_main.c`, lines 491–519, supplies `R_MarkLeaves`. Its
  Git blob is `3fe51464fe8bc160a8dd5588bb3ad8bc10ecf65e`.

The worker uses caller-owned scratch memory. It validates compressed
run lengths, array capacity, leaf indices and parent traversal before
publishing results. The ARM60 runs this code as part of the game.
The earlier 68000 visibility experiment remains in BootHush history.

## BSP and virtual machine ports

These December 15, 2026 adaptations provide the collision, visibility
and object interaction routines used by the campaign.

The ARM60 guest links the C PVS worker and a GPL v2 fixed-point port in
`tideworks_bsp.c`. The sources below are from the same pinned id Software
revision. Git blob IDs identify the files inspected.

* `WinQuake/world.c` (`e1acfea50ce85949e5f00a3350d90c45520d8e9c`) supplied the
  `SV_HullPointContents` traversal, including its plane tie rule.
* `WinQuake/model.c` (`e3bd9fb3737aa1bcf2ebbdb470b80f59b03a750b`) supplied
  `Mod_PointInLeaf` and the clipnode loading logic. The port bounds all
  arrays and rejects backwards child links.
* `WinQuake/bspfile.h` (`308902632bce3a50a6edf7ce873293b31b74f372`) defines
  BSP29 disk records. The initial v8 level used positive axial X/Y
  planes with integral distances. The later 3D levels add Z planes and
  rectangular faces.
* `WinQuake/pr_edict.c` (`544e01a15acadbe1c3a9fcffd8677f69642378f4`),
  `WinQuake/pr_exec.c` (`4f2aa363e62850676a62c8eeeb2ddf1f903b8f17`) and
  `WinQuake/pr_comp.h` (`b237ed5f21234e8877dd8acdd7c1db91089ff8c0`) supplied
  the program layout, loader and interpreter semantics for `tideworks_vm.c`.
  The port preserves statement-relative jumps, float word copies, integer
  truth tests and three-word returns. Only two direct leaf functions are
  accepted. The custom ABI marker, 64-statement execution budget, operand
  checks and original interaction bytecode are specific to this game.

The grid renderer, entity reader, encounter, board driver, HUD and score are
original. The independent game ships [two editable ClasSICK pixel sources](../art/README.md)
under the GPL version 2 option. The Sluice builder uses them on the gate
and Skimmer. All other graphics come from original generators. The historical
multi-character WAD is excluded. Legacy renderer tests can supply their own
synthetic WAD swatches.

## Walking and 3D surfaces

The December 15, 2026 dry walking path in `sluice_play_sim.c` adapts the ordering of gravity,
movement and grounded stair assistance from `SV_Physics_Client`,
`SV_AddGravity` and `SV_WalkMove` in id Software's
[`WinQuake/sv_phys.c`](https://github.com/id-Software/Quake/blob/bf4ac424ce754894ac8f1dae6a3981954bc9852d/WinQuake/sv_phys.c)
(blob `e13c0e443dccc8b3843f87b7ba6c472024d29c6d`, GPL v2). The fixed
15 Hz step, dimensions, jump impulse, flat footprint and axial tests are
local decisions. Swept collision, slopes and water physics remain open.

`tideworks_faces.py` and `surface.c` use the BSP29 disk layouts identified
above with original rectangular geometry and external texture sheets.
`st018_render.c` is an original guest rasterizer. No proprietary level,
texture or sound data were used.

## GPU and music

[st018_gpu.c](st018_gpu.c) and [gpu_hud.c](gpu_hud.c) are original
guest implementations. The lettering, display layout, projection,
polygon subdivision and GP0 command builders were written for this
board. BootHush describes its GPU model and limits in its own
`docs/idea0002-ps1-gpu.md`.

The campaign uses new arrangements of melodies by Grieg and Beethoven.
See the [score credits](../docs/music.md) for instrumentation and
composition sources.
