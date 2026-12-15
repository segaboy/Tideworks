/* SPDX-License-Identifier: GPL-2.0-only
 * Tideworks display setup and instrument panel. World
 * rendering owns rows 0..207 and must restore its own texture page.
 */
#include "gpu_hud.h"

#define GP0 (*(volatile uint32_t *)PS1_GPU_BASE)
#define GP1 (*(volatile uint32_t *)(PS1_GPU_BASE+4))
#define RGB(r,g,b) ((r) | ((g)<<8) | ((b)<<16))
enum {
    INK=RGB(6,13,22), DECK=RGB(13,28,39), RAIL=RGB(37,63,76),
    STEEL=RGB(76,106,118), PALE=RGB(162,198,204), WHITE=RGB(240,251,245),
    CYAN=RGB(59,232,215), GOLD=RGB(255,199,77), RED=RGB(255,94,74)
};

/* Original 5x7 lettering. Rows start at bit 4. Digits precede capitals. */
static const unsigned char font[36][7] = {
    {14,17,19,21,25,17,14}, {4,12,4,4,4,4,14}, {14,17,1,2,4,8,31},
    {30,1,1,14,1,1,30}, {2,6,10,18,31,2,2}, {31,16,16,30,1,1,30},
    {6,8,16,30,17,17,14}, {31,1,2,4,8,8,8}, {14,17,17,14,17,17,14},
    {14,17,17,15,1,2,12},
    {14,17,17,31,17,17,17}, {30,17,17,30,17,17,30}, {15,16,16,16,16,16,15},
    {30,17,17,17,17,17,30}, {31,16,16,30,16,16,31}, {31,16,16,30,16,16,16},
    {15,16,16,23,17,17,15}, {17,17,17,31,17,17,17}, {14,4,4,4,4,4,14},
    {7,2,2,2,2,18,12}, {17,18,20,24,20,18,17}, {16,16,16,16,16,16,31},
    {17,27,21,21,17,17,17}, {17,25,25,21,19,19,17}, {14,17,17,17,17,17,14},
    {30,17,17,30,16,16,16}, {14,17,17,17,21,18,13}, {30,17,17,30,20,18,17},
    {15,16,16,14,1,1,30}, {31,4,4,4,4,4,4}, {17,17,17,17,17,17,14},
    {17,17,17,17,17,10,4}, {17,17,17,21,21,27,17}, {17,17,10,4,10,17,17},
    {17,17,10,4,4,4,4}, {31,1,2,4,8,16,31}
};

static uint32_t xy(unsigned x, unsigned y) { return x | (y<<16); }

static unsigned opaque(unsigned rgb)
{
    unsigned c=((rgb>>3)&31) | ((rgb>>6)&0x3e0) | ((rgb>>9)&0x7c00);
    return c ? c : 0x8000;  /* A zero texel would punch a hole in the wall. */
}

void gpu_init(void)
{
    GP1=0; GP1=0x08000001; GP1=0x05000000; GP1=0x03000000;
    GP0=0xe3000000; GP0=0xe403bd3f; GP0=0xe5000000; GP0=0xe6000000;

    /* Four 8-bit indices per ARM word, two per VRAM word. Keep the
     * sheets at independent 64-word texture page boundaries. */
    const uint32_t *src=(const uint32_t *)(0x20400+WORLD_OFFSET);
    for (unsigned id=0;id<10;++id) {
        GP0=0xa0000000; GP0=xy(id*64,256); GP0=xy(32,64);
        for (unsigned i=0;i<1024;++i) GP0=*src++;
    }

    const uint32_t *palette=(const uint32_t *)(0x20000+WORLD_OFFSET);
    for (unsigned row=0;row<2;++row) {
        GP0=0xa0000000; GP0=xy(0,240+row); GP0=xy(256,1);
        for (unsigned i=0;i<256;i+=2) {
            unsigned lo=row && !i ? 0 : opaque(palette[i]);
            GP0=lo | (opaque(palette[i+1])<<16);
        }
    }

#ifdef TIDEWORKS_CAMPAIGN
    if (player.stage==1 || player.stage==2) {
        const uint32_t *tiles=(const uint32_t *)(0x30000+WORLD_OFFSET);
        for (int id=0;id<(player.stage==2 ? 5 : 4);id++) {
            /* Keep the pads to the right of the display. */
            GP0=0xa0000000; GP0=xy(320+id*64,0); GP0=xy(64,64);
            for (int i=0;i<2048;i++) GP0=*tiles++;
        }
    }
#endif
    /* Direct-color hazard stripes repeat every sixteen pixels. */
    const unsigned dark=opaque(RGB(30,35,45)), gold=opaque(GOLD);
    GP0=0xa0000000; GP0=xy(640,256); GP0=xy(64,64);
    for (unsigned y=0;y<64;++y) {
        for (unsigned x=0;x<64;x+=2) {
            unsigned lo=(x+y)&8 ? gold : dark;
            unsigned hi=(x+y+1)&8 ? gold : dark;
            GP0=lo | (hi<<16);
        }
    }
}

void gpu_hud_init(void)
{
    /* A0h CPU-to-VRAM, two pixels per word. RGB555 (16,16,16) gives
     * unit modulation with GP0 64h. A zero texel leaves the scene intact. */
    const unsigned dot = 0x4210;
    GP0=0xa0000000; GP0=xy(768,256); GP0=xy(6,252);
    for (int g=0;g<36;++g) {
        const volatile unsigned char *rows=font[g];
        for (int y=0;y<7;++y) {
            unsigned b=rows[y];
            GP0=(b&16 ? dot : 0) | (b&8 ? dot<<16 : 0);
            GP0=(b&4  ? dot : 0) | (b&2 ? dot<<16 : 0);
            GP0=b&1 ? dot : 0;
        }
    }
    GP0=0xa0000000; GP0=xy(774,256); GP0=xy(10,140);
    for (int g=0;g<10;++g) {
        const volatile unsigned char *rows=font[g];
        for (int y=0;y<14;++y) {
            unsigned b=rows[y>>1];
            for (unsigned bit=16;bit;bit>>=1) GP0=b&bit ? dot | (dot<<16) : 0;
        }
    }
}

static void page(void)
{
    GP0=0xe2000000;             /* No texture window. */
    GP0=0xe100011c;             /* Direct color page at (768,256). */
}

static void rect(int x,int y,int w,int h,unsigned color)
{
    GP0=0x60000000 | color; GP0=xy(x,y); GP0=xy(w,h);
}

static void glyph(int x,int y,unsigned id,int large,unsigned color)
{
    GP0=0x64000000 | color; GP0=xy(x,y);
    GP0=large ? 6 + id*14*256 : id*7*256;
    GP0=large ? xy(10,14) : xy(5,7);
}

static void text(int x,int y,const char *s,unsigned color)
{
    for (;*s;++s,x+=6) {
        unsigned c=*s;
        if (c!=' ') glyph(x,y,c>='A' ? c-'A'+10 : c-'0',0,color);
    }
}

/* Right-aligned decimal for the bounded health, elevation and error codes. */
static void number(int x,int y,unsigned n,int large,unsigned color)
{
    unsigned hundreds=(n*41)>>12;
    n-=100*hundreds;
    unsigned tens=(n*205)>>11;
    int advance=large ? 12 : 6;
    if (hundreds) glyph(x,y,hundreds,large,color);
    if (hundreds || tens) glyph(x+advance,y,tens,large,color);
    glyph(x+2*advance,y,n-10*tens,large,color);
}

static void instruments(const PlayState *p)
{
    unsigned health=p->hp>30 ? CYAN : RED;
    unsigned key=p->key ? GOLD : STEEL;
    rect(0,208,320,32,INK);
    rect(0,209,320,1,p->hurt ? RED : CYAN);
    rect(0,211,320,27,DECK);
    rect(0,238,320,1,RAIL);
    for (int x=125;x<=249;x+=62) {
        rect(x,213,1,23,INK);
        rect(x+1,213,1,23,RAIL);
    }

    rect(8,222,14,5,RED); rect(13,217,4,15,RED);
    number(25,218,p->hp,1,p->hp>30 ? WHITE : RED);
    text(67,215,"LIFE",PALE);
    for (int i=0;i<5;++i) {
        int x=67+i*10, lit=p->hp>i*20;
        rect(x,226,8,6,lit ? health : RAIL);
        if (lit) rect(x,226,8,1,PALE);
    }

#ifdef TIDEWORKS_CAMPAIGN
    if (p->stage==2) {
        text(134,215,"PUMPS",PALE);
        for (int i=0;i<3;++i) {
            unsigned color=i<p->pumps ? CYAN : i==p->pumps ? GOLD : STEEL;
            glyph(134+i*17,226,10+i,0,color);
            rect(141+i*17,226,6,7,i<p->pumps ? CYAN : RAIL);
        }
        text(194,215,"PRESSURE",PALE);
        rect(194,226,46,7,RAIL);
        if (p->pressure) rect(194,226,p->pressure*3/2,7,p->pressure==30 ? CYAN : GOLD);
        text(257,215,"DRONES",PALE);
        text(257,226,p->kills==2 ? "2 OF 2" : p->kills ? "1 OF 2" : "0 OF 2",
             p->kills==2 ? CYAN : GOLD);
        return;
    }
#endif
    /* Key silhouette and the two vanes of the skimmer. */
    rect(133,220,9,9,key); rect(135,222,5,5,DECK);
    rect(142,223,9,2,key); rect(146,225,2,3,key); rect(149,225,2,2,key);
    text(157,215,"KEY",PALE);
    text(157,226,p->key ? "HELD" : "NONE",p->key ? GOLD : WHITE);
    unsigned target=p->kills ? CYAN : RED;
    rect(194,220,3,7,target); rect(204,220,3,7,target);
    rect(197,223,7,6,target); rect(199,224,3,2,INK);
    text(213,215,"KILLS",PALE);
#ifdef TIDEWORKS_CAMPAIGN
    if (p->stage==VAULT) {
        glyph(213,226,p->kills,0,CYAN);
        text(227,226,"3",PALE);
        rect(221,229,3,1,STEEL);
        text(257,215,"PULSE",PALE);
        for (int i=0;i<5;i++) rect(257+10*i,226,8,7,i<5-p->cooldown ? CYAN : RAIL);
        return;
    }
#endif
    text(213,226,p->kills ? "1" : "0",p->kills ? CYAN : WHITE);
    rect(223,229,18,1,RAIL);

#ifdef TIDEWORKS_CAMPAIGN
    if (p->stage) {
        text(257,215,"CIRCUITS",PALE);
        for (int i=0;i<2;++i) {
            int x=257+i*29, lit=p->circuits&(1<<i);
            text(x,226,i ? "B" : "A",lit ? CYAN : GOLD);
            rect(x+8,226,13,7,lit ? CYAN : RAIL);
            if (lit) rect(x+8,226,13,1,WHITE);
        }
        return;
    }
#endif
    text(257,215,"HEIGHT",PALE);
    number(257,226,p->z,0,WHITE);
    if (!p->grounded) text(280,226,"AIR",GOLD);
    for (int i=0;i<8;++i)
        rect(302,231-2*i,10,1,p->z>32*i ? GOLD : RAIL);
}

/* North-up chart. Merge wall runs to bound GP0 traffic, even on a
 * checkerboard. Only objective and aid locations are marked. Never
 * disclose a skimmer's location through an occluding wall. */
static void chart(const PlayState *p)
{
    const int x=263, y=9;
    rect(x-4,y-4,56,56,INK); rect(x-3,y-3,54,54,RAIL);
    rect(x-2,y-2,52,52,DECK);
    /* The grid only changes when the stage or the door changes. Cache
     * at most eight solid runs per row, including on a checkerboard. */
    static struct { unsigned at, size; } walls[16*8];
    static int n, last;
    int layout=1+p->door;
#ifdef TIDEWORKS_CAMPAIGN
    layout+=2*p->stage;
#endif
    if (layout!=last) {
        last=layout; n=0;
        for (int j=0;j<16;++j) {
            int first=0;
            for (int i=0;i<=16;++i) {
                if (i<16 && play_tile(p,i,j)) continue;
                if (i>first) {
                    walls[n].at=xy(x+3*first,y+3*j);
                    walls[n++].size=xy(3*(i-first),3);
                }
                first=i+1;
            }
        }
    }
    for (int i=0;i<n;i++) {
        GP0=0x60000000 | STEEL; GP0=walls[i].at; GP0=walls[i].size;
    }
    rect(x+22,y-3,5,1,CYAN); rect(x+23,y-4,3,1,CYAN);
    int show_exit=p->kills;
#ifdef TIDEWORKS_CAMPAIGN
    if (p->stage==VAULT) show_exit=p->door;
    else if (p->stage==2) {
        unsigned steam=p->steam>=45 ? RED : p->steam>=30 ? GOLD : STEEL;
        rect(x+24,y+16,21,1,steam);
        rect(x+24,y+28,21,1,steam);
        for (int i=0;i<4;++i) {
            int px=x+3*(i==0 ? 5 : i==3 ? 8 : 12);
            int py=y+3*(i<2 ? 3 : 11);
            int done=i==3 ? p->pressure==30 : i<p->pumps;
            if (!done && i==p->pumps) rect(px-1,py-1,5,5,GOLD);
            rect(px,py,3,3,done ? CYAN : i==p->pumps ? WHITE : RAIL);
        }
        if (p->door) rect(x+2,y+32,5,5,GOLD);
    } else if (p->stage==1 && p->door) {
        show_exit=show_exit && p->circuits==3;
        unsigned grid=p->phase>=48 ? RED : p->phase>=36 ? GOLD : STEEL;
        rect(x+24,y+25,21,1,grid);
        for (int i=0;i<2;i++) {
            int px=x+27+i*12;
            rect(px,y+21,3,3,(p->circuits&(1<<i)) ? CYAN : GOLD);
        }
    }
#endif
    if (
#ifdef TIDEWORKS_CAMPAIGN
        p->stage!=2 && (p->stage!=VAULT || p->key) &&
#endif
        (!p->key || !p->door || show_exit)) {
        int i=!p->key ? KEY_X>>8 : !p->door ? DOOR_X : EXIT_X;
        int j=!p->key ? KEY_Y>>8 : !p->door ? DOOR_Y : EXIT_Y;
        rect(x+3*i-1,y+3*j,5,3,GOLD); rect(x+3*i,y+3*j-1,3,5,GOLD);
    }
    if (!p->med && p->hp<100) {
        int mx=x+3*(MED_X>>8), my=y+3*(MED_Y>>8);
        rect(mx+1,my,1,3,RED); rect(mx,my+1,3,1,RED);
    }
    int px=x+((p->x*3)>>8), py=y+((p->y*3)>>8);
    int dx=(play_cos(p->yaw)*4+128)>>8, dy=(play_sin(p->yaw)*4+128)>>8;
    rect(px-2,py-2,5,5,INK); rect(px-1,py-1,3,3,CYAN);
    rect(px+dx,py+dy,2,2,WHITE);
}

#ifdef TIDEWORKS_CAMPAIGN
/* GP0 62h averages each channel with the underlying world. Restore
 * the font page after each pass so later letters use the right sheet. */
static void glass(int x,int y,int w,int h,unsigned color)
{
    GP0=0xe1000000;
    GP0=0x62000000 | color; GP0=xy(x,y); GP0=xy(w,h);
    page();
}

static void relay_signals(const PlayState *p)
{
    if (p->charge) {
        unsigned alert=p->charge>=30 ? RED : GOLD;
        glass(95,166,130,36,INK);
        rect(97,168,126,32,INK);
        text(104,173,"SENTRY",WHITE);
        for (int i=0;i<4;i++)
            rect(153+i*16,174,13,5,i<p->enemy_hp ? RED : RAIL);
        text(104,187,"CHARGE",alert);
        rect(153,188,62,5,RAIL);
        rect(153,188,(p->charge*353)>>8,5,alert);
    } else if (p->x>=7*256 && p->y>=6*256 && p->y<10*256) {
        unsigned alert=p->phase>=48 ? RED : p->phase>=36 ? GOLD : CYAN;
        glass(92,179,136,25,INK);
        rect(94,181,132,21,INK);
        text(100,185,p->phase>=48 ? "LIVE   SPACE TO JUMP" :
             p->phase>=36 ? "GRID CHARGING" : "GRID SAFE",alert);
        rect(100,196,120,2,CYAN); rect(172,196,24,2,GOLD); rect(196,196,24,2,RED);
        rect(99+p->phase*2,194,3,6,WHITE);
    }
    if (p->stage==1 && p->pad_notice && !p->locked) {
        rect(102,141,116,17,INK);
        text(110,146,p->circuits==3 ? "POWER RESTORED" :
             p->circuits==1 ? "CIRCUIT A ONLINE" : "CIRCUIT B ONLINE",CYAN);
    }
}

static const char *turbine_signals(const PlayState *p)
{
    int x=p->x>>8, y=p->y>>8, tile=turbine_tile(x,y);
    if (p->charge) relay_signals(p);
    else if (x>=8 && y>=4 && y<=9) {
        unsigned color=p->steam>=45 ? RED : p->steam>=30 ? GOLD : CYAN;
        glass(92,179,136,25,INK);
        rect(94,181,132,21,INK);
        text(100,185,p->steam>=45 ? "STEAM   JUMP OR WAIT" :
             p->steam>=30 ? "STEAM RISING" : "VENTS SAFE",color);
        rect(100,196,60,2,CYAN); rect(160,196,30,2,GOLD); rect(190,196,30,2,RED);
        rect(99+p->steam*2,194,3,6,WHITE);
    } else if (p->hunter_hp) {
        rect(104,181,112,20,INK);
        text(111,188,"HUNTER",WHITE);
        for (int i=0;i<3;i++)
            rect(157+i*17,189,14,5,i<p->hunter_hp ? RED : RAIL);
    } else if (p->pumps==3 && !p->door) {
        rect(77,181,166,20,INK);
        text(84,188,p->pressure==30 ? "TAKE OUT INTAKE DRONE" :
             tile==REGULATOR ? "BUILDING PRESSURE" : "STAND ON THE DIAL",GOLD);
        if (p->pressure && p->pressure<30) rect(195,188,p->pressure,7,CYAN);
    }
    if (p->pad_notice && !p->locked) {
        rect(97,141,126,17,INK);
        text(105,146,p->door ? "PRESSURE LOCK OPEN" : p->pumps==3 ? "HUNTER RELEASED" :
             p->pumps==2 ? "PUMP B ONLINE" : "PUMP A ONLINE",p->hunter_hp ? RED : CYAN);
    }
    if (p->door) return "E  EXIT WEST";
    if (p->pumps==3) return p->hunter_hp ? "HOLD F ON HUNTER" :
        p->pressure==30 ? "F  INTAKE DRONE" : "HOLD DIAL PAD";
    if (tile==p->pumps+1) return p->pumps==0 ? "E  START PUMP A" :
        p->pumps==1 ? "E  START PUMP B" : "E  START PUMP C";
    if (p->charge) return "HOLD F ON DRONE";
    if (p->pumps==2 && y>=5 && y<8) return "SPACE JUMP LEDGE";
    return p->pumps==0 ? "FIND PUMP A" : p->pumps==1 ? "FIND PUMP B" : "SOUTH TO PUMP C";
}

static void score_card(const PlayState *p)
{
    unsigned color=p->won ? CYAN : RED;
    glass(0,0,320,208,INK);
    rect(57,64,206,80,INK); rect(57,64,206,2,color);
    rect(59,68,202,23,DECK);
    text(72,76,p->stage==VAULT ? "THE VAULT" : p->stage==2 ? "03  TURBINE" : p->stage ? "02  RELAY" : "01  THE SLUICE",PALE);
    text(186,76,p->won ? "CLEAR" : "SIGNAL LOST",color);
    if (p->won) {
        if (p->stage==VAULT) {
            text(72,99,"DRONES DOWN",PALE);
            glyph(146,99,p->kills,0,CYAN);
            text(159,99,"OF 3",WHITE);
            text(72,112,"ESC   CLOSE",GOLD);
        } else if (p->stage==2) {
            text(72,99,p->first_ticks ? "ALL THREE STAGES CLEAR" : "TURBINE BACK ONLINE",WHITE);
            text(72,112,"E   NEW CAMPAIGN",GOLD);
        } else {
            text(72,99,p->stage ? "E   ENTER TURBINE" : "E   ENTER RELAY",GOLD);
            text(72,112,p->stage ? "NEXT   PRIME THREE PUMPS" : "NEXT   POWER BOTH CIRCUITS",PALE);
        }
    } else {
        text(72,99,p->stage ? "TAKE COVER OR FIRE FIRST" : "KEEP MOVING AND HOLD F",PALE);
    }
    text(72,128,"R   RESTART STAGE",p->won ? PALE : GOLD);
}
#endif

static void objective(const PlayState *p)
{
#ifdef TIDEWORKS_CAMPAIGN
    if (p->stage==VAULT) {
        glass(5,5,112,29,INK);
        rect(5,5,2,29,GOLD);
        text(12,9,"THE VAULT",CYAN);
        text(12,22,!p->key ? "FIND THE KEY" : !p->door ? "E  OPEN GATE" : "E  USE EXIT",GOLD);
        if (p->locked && !p->key) {
            rect(104,130,112,17,INK);
            text(110,135,"GOLD KEY REQUIRED",GOLD);
        }
        if (p->charge) {
            rect(125,8,122,13,INK);
            text(129,11,"SENTRY",RED);
            rect(170,12,72,5,RAIL);
            rect(170,12,(p->charge*409)>>8,5,p->charge>32 ? RED : GOLD);
        }
        if (p->hit_marker) {
            for (int i=-1;i<=1;i+=2) for (int j=-1;j<=1;j+=2)
                for (int k=7;k<=10;k++) rect(159+i*k,103+j*k,2,2,p->hit_marker>3 ? GOLD : RED);
        }
        return;
    }
#endif
    const char *task=!p->key ? "FIND THE KEY" : !p->door ? "E  OPEN GATE" :
                     !p->kills ? "F  FIRE PULSE" : p->x<12*256 ? "MOVE EAST" :
                     p->y<7*256 ? "TURN SOUTH" : p->y<10*256 ? "SPACE JUMP LEDGE" :
                     "E  USE EXIT";
#ifdef TIDEWORKS_CAMPAIGN
    if (p->stage==2) task=turbine_signals(p);
    else if (p->stage && p->door)
        task=!p->kills ? "HOLD F TO FIRE" : p->circuits!=3 ? "STEP ON GOLD PADS" :
             p->y<9*256 ? "CROSS THE GRID" : p->y<11*256 ? "SPACE JUMP LEDGE" :
             "E  USE EXIT";
    glass(5,5,118,29,INK); rect(6,6,116,13,DECK);
    rect(6,20,116,13,INK);
    text(13,9,p->stage==2 ? "03 TURBINE" : p->stage ? "02 RELAY" : "01 SLUICE",CYAN);
    int phase=p->key+p->door+p->kills+(p->circuits&1)+(p->circuits>>1);
    if (p->stage==2) phase=p->pumps+p->kills+(p->pressure==30);
    for (int i=0;i<(p->stage ? 6 : 4);++i)
        rect(74+i*8,11,5,3,i<phase ? CYAN : i==phase ? GOLD : RAIL);
    if (p->stage==1) relay_signals(p);
#else
    rect(5,5,118,29,INK); rect(6,6,116,13,DECK);
    text(13,9,"TIDEWORKS",CYAN);
    int phase=p->key+p->door+p->kills;
    for (int i=0;i<4;++i)
        rect(80+i*10,11,7,3,i<phase ? CYAN : i==phase ? GOLD : RAIL);
#endif
    rect(5,5,2,29,GOLD);
    text(13,23,task,GOLD);
    if (p->ticks<75 && !p->key
#ifdef TIDEWORKS_CAMPAIGN
        && p->stage!=2
#endif
       ) {
        rect(5,188,149,15,INK);
        text(11,192,"WASD MOVE   ARROWS TURN",WHITE);
    }
    if (p->locked) {
        rect(111,141,98,17,INK);
        text(121,146,"ACCESS DENIED",RED);
    }
}

#ifdef TIDEWORKS_CAMPAIGN
#include "vault_emitter.h"
#endif
void gpu_hud(const PlayState *p)
{
    page();
    instruments(p);
    chart(p);
    if (p->won || !p->hp) {
#ifdef TIDEWORKS_CAMPAIGN
        score_card(p);
#else
        unsigned color=p->won ? CYAN : RED;
        rect(80,81,160,46,INK); rect(80,81,160,2,color);
        rect(82,85,156,20,DECK);
        if (p->won) text(107,92,"TIDEWORKS COMPLETE",WHITE);
        else text(128,92,"SIGNAL LOST",RED);
        text(125,113,"R TO RESTART",GOLD);
#endif
        return;
    }
#ifdef TIDEWORKS_CAMPAIGN
    if (p->stage==VAULT) vault_emitter(p);
#endif
    objective(p);
    unsigned focus=p->flash ? GOLD : WHITE;
    for (int i=-1;i<=1;i+=2) {
        rect(157+6*i,102,6,4,INK); rect(158+6*i,103,4,2,focus);
        rect(158,101+6*i,4,6,INK); rect(159,102+6*i,2,4,focus);
    }
    if (p->flash) {
        rect(157,101,6,6,CYAN); rect(158,102,4,4,WHITE);
    }
    if (p->hurt>10) {
        rect(0,0,320,3,RED); rect(0,3,3,205,RED); rect(317,3,3,205,RED);
    }
}

void gpu_error(unsigned code)
{
    page();
    rect(0,0,320,240,INK);
    rect(64,90,192,60,DECK); rect(64,90,192,2,RED);
    text(76,103,"TIDEWORKS",CYAN);
    text(76,117,"STARTUP ERROR",WHITE);
    number(210,103,code&255,1,GOLD);
    text(76,135,
#ifdef TIDEWORKS_CAMPAIGN
         code==31 ? "PAD CPU TIMEOUT" : code==32 ? "GRID CPU TIMEOUT" :
         code==33 ? "SENTRY CPU TIMEOUT" : code==34 ? "INVALID WORKER REPLY" :
         code==41 ? "PUMP CPU TIMEOUT" : code==42 ? "PRESSURE CPU TIMEOUT" :
         code==43 ? "STEAM CPU TIMEOUT" : code==44 ? "ROTOR CPU TIMEOUT" :
         code==45 ? "INVALID PUMP REPLY" : code==46 ? "INVALID PRESSURE REPLY" :
         code==47 ? "INVALID STEAM REPLY" : code==48 ? "INVALID ROTOR REPLY" :
#endif
         code==30 ? "RENDER TIMEOUT" : code>=20 ? "INVALID SURFACES" :
         code>=13 ? "INVALID GAME RULES" : "INVALID LEVEL DATA",RED);
}
