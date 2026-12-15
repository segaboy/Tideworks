/* SPDX-License-Identifier: GPL-2.0-only
 * Walking physics adapted 2026-12-15 from WinQuake/sv_phys.c.
 * Upstream portions Copyright (C) 1996-1997 Id Software, Inc.
 * See UPSTREAM.md for the original GPL notice and warranty disclaimer.
 *
 * Tideworks, an original 15 Hz guest level for The Sluice.
 * The intake and dry well lie west of the locked pump hall. Its southeast
 * channel leads to the spillway. Positions and directions have 8 fraction bits.
 */
#include "play_sim.h"

#ifdef TIDEWORKS_CAMPAIGN
#include "turbine.h"
#endif

#define GRID ((const char *)GRID_OFFSET)

enum { FORWARD = 1, BACK = 2, LEFT = 4, RIGHT = 8, TURN_L = 16, TURN_R = 32,
       USE = 64, PULSE = 128, RESTART = 256 };

#ifdef TIDEWORKS_3D
enum { JUMP = 512, CEILING = 384, BODY = 152, STEP = 32, LIFT = 48, GRAVITY = 7 };
#endif

int play_tile(const PlayState *s, int x, int y)
{
    if ((unsigned)x >= 16 || (unsigned)y >= 16) return 1;
    int c = GRID[y*16+x];
    if (c=='.' || (c=='4' && s->door)) return 0;
    return c>='1' && c<='5' ? c-'0' : 1;
}

void play_init(PlayState *s)
{
    s->x = origins[0];
    s->y = origins[1];
    s->yaw = 0;
    s->hp = 100;
    s->key = s->door = s->kills = s->won = 0;
    s->enemy_x = origins[2];
    s->enemy_y = origins[3];
    s->enemy_hp = 2;
    s->enemy_dir = 1;
    s->ticks = s->hurt = s->flash = s->enemy_flash = 0;
    s->cooldown = s->locked = s->med = 0;
    s->last_keys = 0;
#ifdef TIDEWORKS_3D
    /* Spawn origins are cell centers, clear of adjoining risers. */
    s->z = s->max_z = floor_height(s->x, s->y);
    s->grounded = 1;
    s->vz = s->jumps = s->landings = s->blocked_step = 0;
#endif
#ifdef TIDEWORKS_CAMPAIGN
    s->circuits=s->phase=s->charge=0;
    s->on_grid=s->floor_hits=s->shots=s->pulse_hits=0;
    s->transfers=s->pad_notice=0;
    s->pumps=s->pressure=s->steam=s->rotor=0;
    s->hunter_hp=s->hunter_x=s->hunter_y=s->hunter_flash=0;
    s->pitch=s->hit_marker=s->guard_flash=s->guard_hp=0;
    s->alerted=0;
    if (s->stage==VAULT) {
        s->enemy_hp=3;
        s->hunter_x=11*256+128;
        s->hunter_y=8*256+128;
        s->hunter_hp=4;
        s->guard_hp=4;
        s->charge=sentry_charge(0);
    } else if (s->stage==2) {
        s->enemy_hp=4;
        turbine_reset(s);
        if (map_error) return;
        s->charge=sentry_charge(0);
        if (!map_error) ++s->transfers;
    } else if (s->stage) {
        s->enemy_hp=4;
        relay_reset(s);
    }
#endif
}

static int magnitude(int d) { return d < 0 ? -d : d; }

static int close_to(const PlayState *s, int x, int y, int radius)
{
    int dx = x - s->x, dy = y - s->y;
    return dx * dx + dy * dy <= radius * radius;
}

/* A square hull smaller than one cell can touch at most four cells. Test
 * each axis separately so a step into a wall can slide along its face.
 * The maximum component of a step is 48, smaller than the hull radius.
 */
static int blocked(const PlayState *s, int x, int y)
{
    int x0 = (x - 52) >> 8, x1 = (x + 52) >> 8;
    int y0 = (y - 52) >> 8, y1 = (y + 52) >> 8;
    if (!s->door && x0<=DOOR_X && x1>=DOOR_X && y0<=DOOR_Y && y1>=DOOR_Y) return 1;
    return hull_contents(x-52,y-52)!=-1 || hull_contents(x+52,y-52)!=-1 ||
           hull_contents(x-52,y+52)!=-1 || hull_contents(x+52,y+52)!=-1;
}

static void slide(const PlayState *s, int *x, int *y, int dx, int dy)
{
    if (dx && !blocked(s, *x + dx, *y)) *x += dx;
    if (dy && !blocked(s, *x, *y + dy)) *y += dy;
}

#ifdef TIDEWORKS_3D
/* Fixed-step adaptation of the dry-walk path of WinQuake/sv_phys.c
 * (SV_Physics_Client, SV_AddGravity, SV_WalkMove), id Software 1996-1997,
 * GPL-2.0, commit bf4ac424ce754894ac8f1dae6a3981954bc9852d. Gravity
 * precedes movement and stair assistance requires prior ground contact.
 * The guest uses integral, axis-aligned floor faces and a level ceiling.
 * A footprint test replaces swept hull traces and slope classification.
 * The jump impulse and dimensions are specific to this level.
 */
static int support(int x, int y)
{
    int z = floor_height(x-52, y-52);
    int other = floor_height(x+52, y-52);
    if (other > z) z = other;
    other = floor_height(x-52, y+52);
    if (other > z) z = other;
    other = floor_height(x+52, y+52);
    return other > z ? other : z;
}

static void walk_axis(PlayState *s, int x, int y, int reach)
{
    if (blocked(s, x, y)) return;
    int floor = support(x, y);
    if (floor > reach || floor > CEILING - BODY) {
        s->blocked_step = 1;
        return;
    }
    s->x = x;
    s->y = y;
}

static void walk(PlayState *s, int dx, int dy, uint32_t pressed)
{
    s->blocked_step = 0;
    if (s->grounded && (pressed & JUMP)) {
        s->grounded = 0;
        s->vz = LIFT;
        ++s->jumps;
    }
    s->vz -= GRAVITY;
    int feet = s->z + s->vz;
    if (feet >= CEILING - BODY) {
        feet = CEILING - BODY;
        s->vz = 0;
    }

    /* A descending body can land on a surface it cleared. While rising,
     * its feet must reach the top before the leading edge can enter.
     * Both axes share one step budget, even on a diagonal. */
    int reach = s->grounded ? s->z + STEP : (feet > s->z ? feet : s->z);
    if (dx) walk_axis(s, s->x + dx, s->y, reach);
    if (dy) walk_axis(s, s->x, s->y + dy, reach);
    int floor = support(s->x, s->y);
    if (feet <= floor) {
        if (!s->grounded) ++s->landings;
        s->grounded = 1;
        feet = floor;
        s->vz = 0;
    } else {
        s->grounded = 0;
    }
    s->z = feet;
    if (feet > s->max_z) s->max_z = feet;
}
#endif

/* First solid cell along a segment from the player's center. Compare
 * crossing times by cross multiplication. A ray through a grid corner
 * cannot pass through either of its two adjacent solid cells.
 */
static int trace(const PlayState *s, int dx, int dy)
{
    int x = s->x >> 8, y = s->y >> 8;
    int end_x = (s->x + dx) >> 8, end_y = (s->y + dy) >> 8;
    int sx = dx < 0 ? -1 : 1, sy = dy < 0 ? -1 : 1;
    int ax = magnitude(dx), ay = magnitude(dy);
    int tx = (dx < 0 ? s->x & 255 : 256 - (s->x & 255)) * ay;
    int ty = (dy < 0 ? s->y & 255 : 256 - (s->y & 255)) * ax;
    while (x != end_x || y != end_y) {
        int cross_x = x != end_x && (y == end_y || tx <= ty);
        int cross_y = y != end_y && (x == end_x || ty <= tx);
        if (cross_x && cross_y) {
            int tile = play_tile(s, x + sx, y);
            if (tile) return tile;
            tile = play_tile(s, x, y + sy);
            if (tile) return tile;
        }
        if (cross_x) { x += sx; tx += ay * 256; }
        if (cross_y) { y += sy; ty += ax * 256; }
        int tile = play_tile(s, x, y);
        if (tile) return tile;
    }
    return 0;
}

static int chase_step(int d)
{
    return d < -16 ? -16 : d > 16 ? 16 : d;
}

static void skimmer(PlayState *s, int c, int sn, int pulse)
{
    int dx = s->enemy_x - s->x, dy = s->enemy_y - s->y;
    int visible = s->door && !trace(s, dx, dy);
    int ahead = dx * c + dy * sn;
    int side = magnitude(dy * c - dx * sn);
    if (pulse && visible && ahead > 0 && side <= 80 * 256 + ahead / 8) {
        s->enemy_flash = 3;
#ifdef TIDEWORKS_CAMPAIGN
        if (s->stage) ++s->pulse_hits;
#endif
        if (--s->enemy_hp == 0) {
            s->kills = 1;
            s->locked = 0;
            return;
        }
    }
#ifdef TIDEWORKS_CAMPAIGN
    if (s->stage) return; /* The Relay sentry holds its position. */
#endif
    if (!visible) {
        /* Guard the gate's sight line even if the player waits at spawn.
         * After a chase, reverse at a wall when the player leaves view. */
        if (!s->door) {
            if (s->enemy_y >= origins[3]+128) s->enemy_dir = -1;
            if (s->enemy_y <= origins[3]-128) s->enemy_dir = 1;
        }
        int old_y = s->enemy_y;
        slide(s, &s->enemy_x, &s->enemy_y, 0, s->enemy_dir * 12);
        if (old_y == s->enemy_y) s->enemy_dir = -s->enemy_dir;
    } else if (!close_to(s, s->enemy_x, s->enemy_y, 132)) {
        slide(s, &s->enemy_x, &s->enemy_y, chase_step(-dx), chase_step(-dy));
    } else if (!s->hurt) {
        s->hp -= 20;
        s->hurt = 15;
    }
}

#ifdef TIDEWORKS_CAMPAIGN
static void strike(PlayState *s)
{
    if (s->hurt) return;
    s->hp-=20;
    s->hurt=15;
}

/* Match the ST018's camera rotation before testing the reticle against
 * each hovering sprite. A distant target gets a small angular tolerance. */
static int aimed(const PlayState *s, int dx, int dy, int z, int c, int sn)
{
    int d=(dx*c+dy*sn)>>8;
    int side=(dy*c-dx*sn)>>8;
    int down=s->z+112-z;
    int cp=play_cos(s->pitch), sp=play_sin(s->pitch);
    int depth=(cp*d-sp*down)>>8;
    int vertical=(cp*down+sp*d)>>8;
    int radius=85+(depth>>5);
    return depth>=40 && magnitude(side)<=radius && magnitude(vertical)<=radius;
}

static void pursue(PlayState *s,int *x,int *y,int hp)
{
    if (!hp || trace(s,*x-s->x,*y-s->y)) return;
    if (close_to(s,*x,*y,155)) strike(s);
    else slide(s,x,y,chase_step(s->x-*x),chase_step(s->y-*y));
}

static void vault_step(PlayState *s,int c,int sn,int pulse)
{
    if (s->hunter_flash) --s->hunter_flash;
    if (s->guard_flash) --s->guard_flash;
    if (s->hit_marker) --s->hit_marker;
    if (pulse) {
        int nearest=0x7fffffff;
        int *hit=0, *flash=0;
        for (int n=0;n<3;n++) {
            int *hp=n==0 ? &s->enemy_hp : n==1 ? &s->hunter_hp : &s->guard_hp;
            if (!*hp) continue;
            int x=n==0 ? s->enemy_x : n==1 ? s->hunter_x : GUARD_X;
            int y=n==0 ? s->enemy_y : n==1 ? s->hunter_y : GUARD_Y;
            int dx=x-s->x,dy=y-s->y,dist=dx*dx+dy*dy;
            int z=n==2 ? GUARD_Z : 120+floor_height(x,y);
            if (dist>=nearest || !aimed(s,dx,dy,z,c,sn) || trace(s,dx,dy)) continue;
            nearest=dist; hit=hp;
            flash=n==0 ? &s->enemy_flash : n==1 ? &s->hunter_flash : &s->guard_flash;
        }
        if (hit) {
            ++s->pulse_hits;
            *flash=3;
            s->hit_marker=3;
            if (--*hit==0) { ++s->kills; s->hit_marker=6; }
        }
    }
    if (s->alerted) pursue(s,&s->enemy_x,&s->enemy_y,s->enemy_hp);
    if (s->door) pursue(s,&s->hunter_x,&s->hunter_y,s->hunter_hp);
    int tracking=s->door && s->guard_hp && !trace(s,GUARD_X-s->x,GUARD_Y-s->y);
    s->charge=sentry_charge(tracking ? 2 : 1);
    if (s->charge==45) { strike(s); ++s->shots; }
    ++s->transfers;
}

/* The intake gun tracks only once A supplies power. A mobile custodian
 * breaks free at C. It can pursue around the pressure gallery, but the
 * impeller lip keeps it on the upper deck. */
static void turbine_step(PlayState *s, int c, int sn, int pulse, int use)
{
    int tile=turbine_tile(s->x>>8,s->y>>8);
    int pump=use && s->grounded && tile<=PUMP_C ? tile : 0;
    int before=s->pumps;
    if (s->pad_notice) --s->pad_notice;
    turbine_tick(s,pump,s->grounded && tile==REGULATOR);
    if (map_error) return;
    ++s->transfers;
    if (s->pumps!=before) {
        s->pad_notice=18;
        s->locked=0;
        if (s->pumps==PUMP_C) {
            s->hunter_x=8*256+128;
            s->hunter_y=11*256+128;
            s->hunter_hp=3;
        }
    } else if (pump>before) s->locked=20;

    int dx=s->enemy_x-s->x,dy=s->enemy_y-s->y;
    int tracking=s->enemy_hp && s->pumps && !trace(s,dx,dy);
    if (tracking && pulse) {
        int ahead=dx*c+dy*sn;
        if (ahead>0 && magnitude(dy*c-dx*sn)<=80*256+ahead/8) {
            s->enemy_flash=3;
            ++s->pulse_hits;
            if (!--s->enemy_hp) { ++s->kills; tracking=0; }
        }
    }
    if (s->enemy_hp || s->charge) {
        s->charge=sentry_charge(tracking ? 2 : 1);
        if (map_error) return;
        if (s->charge==45) { strike(s); ++s->shots; }
    }
    if (s->hunter_flash) --s->hunter_flash;
    if (s->hunter_hp) {
        dx=s->hunter_x-s->x;
        dy=s->hunter_y-s->y;
        if (!trace(s,dx,dy)) {
            int ahead=dx*c+dy*sn;
            if (pulse && ahead>0 && magnitude(dy*c-dx*sn)<=80*256+ahead/8) {
                s->hunter_flash=3;
                ++s->pulse_hits;
                if (!--s->hunter_hp) ++s->kills;
            }
            if (s->hunter_hp) {
                if (close_to(s,s->hunter_x,s->hunter_y,150)) strike(s);
                else {
                    int sy=chase_step(-dy);
                    if (s->hunter_y+sy<9*256+52) sy=0;
                    slide(s,&s->hunter_x,&s->hunter_y,chase_step(-dx),sy);
                }
            }
        }
    }
    s->on_grid=s->grounded && tile==VENT;
    if (s->on_grid && s->steam>=45 && !s->hurt) {
        strike(s);
        ++s->floor_hits;
    }
    if (!s->door && s->pressure==30 && s->kills==2) {
        s->door=1;
        s->pad_notice=18;
        s->locked=0;
    }
    if (use && s->hp && !pump) {
        int facing=trace(s,c+c/4,sn+sn/4);
        if (facing==5 && s->door) s->won=1;
        else if (facing==4 || facing==5) s->locked=20;
    }
}
#endif

void play_step(PlayState *s, uint32_t keys)
{
    uint32_t pressed = keys & ~s->last_keys;
    if (pressed & RESTART) play_init(s);
    s->last_keys = keys;
    if ((pressed & RESTART) || s->won || !s->hp) return;

    s->ticks = (s->ticks + 1u) & 0x7fffffffu;
    if (s->hurt) --s->hurt;
    if (s->flash) --s->flash;
    if (s->enemy_flash) --s->enemy_flash;
    if (s->cooldown) --s->cooldown;
    if (s->locked) --s->locked;

    s->yaw = (s->yaw + 4 * (!!(keys & TURN_R) - !!(keys & TURN_L))) & 255;
#ifdef TIDEWORKS_CAMPAIGN
    /* Two signed relative axes, one revolution per 256 units. */
    s->yaw=(s->yaw+(int8_t)(keys>>16))&255;
    if (s->stage==VAULT) {
        if (keys & (FORWARD|BACK|LEFT|RIGHT|PULSE|USE|JUMP)) s->alerted=1;
        s->pitch+=(int8_t)(keys>>24);
        s->pitch += 2 * (!!(keys & 1024) - !!(keys & 2048));
        if (s->pitch>28) s->pitch=28;
        if (s->pitch< -28) s->pitch=-28;
        if (keys&4096) s->pitch=0;
    }
#endif
    int c = play_cos(s->yaw), sn = play_sin(s->yaw);
    int forward = !!(keys & FORWARD) - !!(keys & BACK);
    int right = !!(keys & RIGHT) - !!(keys & LEFT);
    int step = forward && right ? 34 : 48;
#ifdef TIDEWORKS_3D
    walk(s, step * (forward * c - right * sn) / 256,
            step * (forward * sn + right * c) / 256, pressed);
#else
    slide(s, &s->x, &s->y, step * (forward * c - right * sn) / 256,
                            step * (forward * sn + right * c) / 256);
#endif

    if (
#ifdef TIDEWORKS_CAMPAIGN
        s->stage!=2 &&
#endif
        (interaction(s,close_to(s, KEY_X, KEY_Y, 144),0)&1)) {
        s->key = 1;
        s->locked = 0;
    }
    if (!s->med && s->hp < 100 && close_to(s, MED_X, MED_Y, 144)) {
        s->med = 1;
        s->hp = s->hp > 60 ? 100 : s->hp + 40;
    }
    int pulse = (keys & PULSE) && !s->cooldown;
    if (pulse) { s->flash = 2; s->cooldown = 5; }
#ifdef TIDEWORKS_CAMPAIGN
    if (s->stage==2) {
        turbine_step(s,c,sn,pulse,pressed&USE);
        return;
    }
    if (s->stage==VAULT) {
        vault_step(s,c,sn,pulse);
    } else {
        if (s->enemy_hp) skimmer(s, c, sn, pulse);
        if (s->stage==1) {
            int tracking=s->enemy_hp && s->door && !trace(s,s->enemy_x-s->x,s->enemy_y-s->y);
            relay_tick(s,tracking);
        }
    }
    if (map_error) return;
#else
    if (s->enemy_hp) skimmer(s, c, sn, pulse);
#endif
    if ((keys & USE) && s->hp) {
        int tile = trace(s, c + c / 4, sn + sn / 4);
        if (tile == 4 || tile == 5) {
            int flags=interaction(s,0,tile);
            if (flags&1) s->door=1;
            if (flags&2) s->won=1;
            if (flags&4) s->locked=20;
        }
    }
}
