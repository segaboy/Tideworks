/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef TIDEWORKS_TURBINE_H
#define TIDEWORKS_TURBINE_H
#include "play_sim.h"

void turbine_reset(PlayState *s);
/* pump is the console selected by a fresh Use press (1..3, 0 for none).
 * regulator is nonzero only while grounded on the regulator. */
void turbine_tick(PlayState *s, int pump, int regulator);
#endif
