/* SPDX-License-Identifier: GPL-2.0-only
 * ARM60 side of the four Turbine links. Each worker owns its own state.
 * Sensor inputs come from the last completed frame so all links can run
 * concurrently. Do not commit partial replies to the simulation.
 */
#include "turbine.h"

#define BRIDGE ((volatile uint8_t *)(ARM60_GENESIS_RAM_BASE + 0x620))
#define TIMER (*(volatile uint32_t *)ARM60_TIMER_US)
static unsigned tag;

static void exchange(PlayState *s, unsigned pumps, unsigned regulator,
                     unsigned vents, unsigned rotor)
{
    static const unsigned limit[] = {3, 30, 59, 31};
    unsigned result[4];
    /* Alternate even across restarts, so reset cannot accept an old reply. */
    tag = (tag ^ 128) | 64;
    BRIDGE[0] = tag | pumps;
    BRIDGE[1] = tag | regulator;
    BRIDGE[2] = tag | vents;
    BRIDGE[3] = tag | rotor;
    uint32_t start = TIMER;
    for (unsigned i = 0; i < 4; ++i) {
        unsigned reply;
        while (((reply = BRIDGE[4+i]) & 192) != tag) {
            if (TIMER - start >= 20000) {
                map_error = 41 + i;
                return;
            }
            __asm__ volatile ("swi 0" ::: "memory");
        }
        result[i] = reply & 63;
        if (result[i] > limit[i] || (!pumps && result[i])) {
            map_error = 45 + i;
            return;
        }
    }
    s->pumps = result[0];
    s->pressure = result[1];
    s->steam = result[2];
    s->rotor = result[3];
}

void turbine_reset(PlayState *s)
{
    exchange(s, 0, 0, 0, 0);
}

void turbine_tick(PlayState *s, int pump, int regulator)
{
    unsigned connected = s->pumps == 3;
    exchange(s, 4 | (pump & 3), 4 | (connected << 1) | !!regulator,
             1, 4 | connected | ((s->pressure == 30) << 1));
}
