/* SPDX-License-Identifier: GPL-2.0-only
 * Tideworks v10 ST018 guest. Transform the level's axial BSP faces and
 * send affine primitives to GP0. All positions are in 1/256 tile units.
 */
#include "render_job.h"
#include "play_sim.h"
#include "surface.h"

#define DRAM(addr) (ST018_DRAM_BASE+(addr))
#define JOB ((volatile RenderJob *)DRAM(JOB_OFFSET))
#define P ((const PlayState *)DRAM(0x10000))
#define SINE ((const int *)DRAM(0x2a400))
#define INV ((const int *)DRAM(0x2a800))
#define FACES ((const Surface *)DRAM(SURFACE_DATA_OFFSET))
#define RANGES ((const uint32_t *)DRAM(SURFACE_LEAF_OFFSET))
#define GP0 (*(volatile uint32_t *)PS1_GPU_BASE)

/* The Sluice has one deck and roof per open tile and at most one opaque
 * wall or riser per edge. Index the original leaf lists once in Dreamcast
 * RAM. The order of tiles along any camera ray is monotone in both axes. */
typedef struct {
    const Surface *floor, *roof, *wall[4];
    unsigned leaf;
} Cell;
#define CELLS ((Cell (*)[16])ST018_SCRATCH_BASE)

static void build_index(void)
{
    for (int y=0;y<16;y++) for (int x=0;x<16;x++) {
        Cell *cell=&CELLS[y][x];
        cell->leaf=0;
        for (int i=0;i<4;i++) cell->wall[i]=0;
    }
    for (int l=0;l<3;l++) for (unsigned i=RANGES[l];i<RANGES[l+1];i++) {
        const Surface *a=&FACES[i];
        if (a->axis==2) {
            for (int y=a->v0>>8;y<(a->v1>>8);y++)
                for (int x=a->u0>>8;x<(a->u1>>8);x++) {
                    Cell *cell=&CELLS[y][x];
                    if (a->side) cell->roof=a;
                    else { cell->floor=a; cell->leaf=1u<<l; }
                }
        } else {
            int k=(a->dist>>8)-a->side;
            if ((unsigned)k>=16) continue;
            for (int j=a->u0>>8;j<(a->u1>>8);j++) {
                Cell *cell=a->axis ? &CELLS[k][j] : &CELLS[j][k];
                cell->wall[a->axis*2+a->side]=a;
            }
        }
    }
}

static int cx,cy,eye,c,s;
#ifdef TIDEWORKS_CAMPAIGN
static int tilt,pcos,psin;
#else
#define tilt 0
#endif
static unsigned packets,visible;
typedef struct { int x,y,d,u,v; } Point;
typedef struct { unsigned xy,uv; } Projected;
static int mag(int x) { return x<0 ? -x : x; }

static void setup(Point *p,int x,int y,int z,int u,int v)
{
    x-=cx; y-=cy;
    p->x=(y*c-x*s+128)>>8;
    p->d=(x*c+y*s+128)>>8;
    p->y=eye-z;
    p->u=u; p->v=v;
}

/* Clip with a guard band. The projection stays within the GPU primitive
 * size limit (1023 x 511) even for a wall crossing the near plane. */
static int distance(const Point *p,int plane)
{
    switch (plane) {
    case 1: return p->d-32;
    case 2: return p->d+p->x;
    case 4: return p->d-p->x;
    case 8: return p->d+p->y;
    default:return p->d-p->y;
    }
}

static void cross_edge(Point *q,const Point *a,const Point *b,int da,int db)
{
    /* Always start inside. Reversing a shared edge must round identically. */
    int t=(da*INV[da-db]+8)>>4;
#define MIX(k) q->k=a->k+(((b->k-a->k)*t+32768)>>16)
    MIX(x); MIX(y); MIX(d); MIX(u); MIX(v);
#undef MIX
}

static int clip(Point *out,const Point *in,int n,int plane)
{
    int count=0;
    const Point *a=&in[n-1];
    int da=distance(a,plane);
    for (int j=0;j<n;j++) {
        const Point *b=&in[j];
        int db=distance(b,plane);
        if (da>0 && db<0) cross_edge(&out[count++],a,b,da,db);
        if (db>0 && da<0) cross_edge(&out[count++],b,a,db,da);
        if (db>=0) {
            Point *q=&out[count++];
            q->x=b->x; q->y=b->y; q->d=b->d; q->u=b->u; q->v=b->v;
        }
        a=b; da=db;
    }
    return count;
}

/* Emit quads directly in GP0 strip order. Most deck and wall segments
 * need no clipping, so avoid staging and reloading a projected array. */
static inline void corner(const Point *a,unsigned tag)
{
    int scale=INV[a->d]*10;
    int x=160+((a->x*scale+32768)>>16);
    int y=104+((a->y*scale+32768)>>16);
    GP0=((unsigned)x&65535) | ((unsigned)y<<16);
    GP0=((a->u+2)>>2) | (((a->v+2)>>2)<<8) | tag;
}

static void polygon(Point *in,unsigned page,unsigned light,unsigned clut)
{
#ifdef TIDEWORKS_CAMPAIGN
    /* Rotate before clipping, with the same rounding on every shared edge. */
    if (tilt) for (int j=0;j<4;j++) {
        int d=in[j].d,y=in[j].y;
        in[j].d=(d*pcos-y*psin+128)>>8;
        in[j].y=(y*pcos+d*psin+128)>>8;
    }
#endif
    int some=0,all=31;
    for (int j=0;j<4;j++) {
        int d=in[j].d,x=in[j].x,y=in[j].y;
        int bits=(d<32) | ((d < -x)<<1) | ((d<x)<<2) | ((d < -y)<<3) | ((d<y)<<4);
        some|=bits; all&=bits;
    }
    if (all) return;
    Point tmp[12];
    Point *out=tmp;
    int n=4;
    for (int plane=1;plane<=some;plane*=2) {
        if (!(some&plane)) continue;
        n=clip(out,in,n,plane);
        if (n<3) return;
        Point *swap=in; in=out; out=swap;
    }
    if (n==4) {
        GP0=0x2c000000 | light;
        corner(in,clut<<22); corner(in+1,page<<16);
        corner(in+3,0); corner(in+2,0);
        ++packets;
        return;
    }
    Projected p[12];
    for (int i=0;i<n;i++) {
        const Point *a=&in[i];
        int scale=INV[a->d]*10;
        int x=160+((a->x*scale+32768)>>16);
        int y=104+((a->y*scale+32768)>>16);
        p[i].xy=((unsigned)x&65535) | ((unsigned)y<<16);
        p[i].uv=((a->u+2)>>2) | (((a->v+2)>>2)<<8);
    }
    /* Split other clipped polygons into a triangle fan. */
    for (int i=1;i+1<n;i++) {
        GP0=0x24000000 | light;
        GP0=p[0].xy; GP0=p[0].uv | (clut<<22);
        GP0=p[i].xy; GP0=p[i].uv | (page<<16);
        GP0=p[i+1].xy; GP0=p[i+1].uv;
        ++packets;
    }
}

static unsigned tint(int level)
{
    if (level<55) level=55;
    return (unsigned)(level*0x010101+0x080400);
}

static void deck(const Surface *a,int x,int y,int d)
{
    int z=a->dist;
    if ((!tilt && d+184<(mag(eye-z)*3>>1)) || (a->side ? eye>=z : eye<=z)) return;
    ++visible;
    unsigned light=tint((a->side ? 121 : 139)-(d>>4));
    unsigned page=0x90+a->material;
#ifdef TIDEWORKS_CAMPAIGN
    if (P->stage==2 && !a->side) {
        int tile=turbine_tile(x>>8,y>>8);
        if (tile) {
            page=0x104+tile;
            if (tile==VENT)
                light=P->steam>=45 ? 0x1830ff : P->steam>=30 ? 0x2080ff : 0xa4894a;
            else if (tile==REGULATOR)
                light=P->pressure==30 ? 0xc6ff60 : 0x705a32+(P->pressure<<10);
            else
                light=tile<=P->pumps ? 0xbcff42 : tile==P->pumps+1 ? 0x6eb4ff : 0x584c45;
        }
    } else if (P->stage==1 && !a->side) {
        int tile=relay_tile(x>>8,y>>8);
        if (tile==1 || tile==2) {
            page=0x105+((P->circuits&tile) ? 2 : tile-1);
            light=0x909090;
        } else if (tile==3) {
            page=0x108;
            light=P->phase>=48 ? 0x1010ff : P->phase>=36 ? 0x1370ef : 0x917142;
        }
    }
#endif
    /* GP0 interpolates UV in screen space. Shorten edges that recede
     * toward the horizon, keeping long edges across constant depth. */
    int step=d<400 ? 64 : d<790 ? 128 : 256;
    int du=c ? step : 256, dv=s ? step : 256;
    Point p[12];
    for (int v=0;v<256;v+=dv) for (int u=0;u<256;u+=du) {
        setup(&p[0],x+u,y+v,z,u,v);
        setup(&p[1],x+u+du,y+v,z,u+du,v);
        setup(&p[2],x+u+du,y+v+dv,z,u+du,v+dv);
        setup(&p[3],x+u,y+v+dv,z,u,v+dv);
        polygon(p,page,light,240);
    }
}

static void wall(const Surface *a,int along,int d)
{
    if (a->material==3 && P->door) return;
    int origin=a->axis ? cy : cx;
    if (a->side ? origin>=a->dist : origin<=a->dist) return;
    ++visible;
    int id=a->material;
    int flip=a->axis ^ !a->side;
    unsigned page=id==7 ? 0x11a : 0x90+id;
    unsigned light=tint(id>=3 ? 130 : (a->axis ? 120 : 148)-(d>>4));
    int slope=mag(a->axis ? c : s);
    int step=!slope ? 256 : d<320 ? 32 : d<600 ? 64 : d<1030 ? 128 : 256;
    int height=!slope ? 384 : d<380 ? 64 : d<720 ? 128 : d<1100 ? 192 : 384;
    int vs=(id==3 || id==4) ? ((256*INV[a->v1-a->v0])>>4) : 0;
    Point p[12];
    for (int u=0;u<256;u+=step) {
        int x=a->axis ? along+u : a->dist;
        int y=a->axis ? a->dist : along+u;
        int dx=a->axis ? step : 0, dy=step-dx;
        int left=flip ? 256-u : u, right=flip ? left-step : left+step;
        Point l,r;
        setup(&l,x,y,0,0,0);
        setup(&r,x+dx,y+dy,0,0,0);
        int far=l.d>r.d ? l.d : r.d;
        if (!tilt && (far<32 || (l.x>l.d && r.x>r.d) || (l.x < -l.d && r.x < -r.d))) continue;
        for (int bottom=a->v0;bottom<a->v1;bottom+=height) {
            int top=bottom+height<a->v1 ? bottom+height : a->v1;
            if (!tilt && (eye-top>far || bottom-eye>far)) continue;
            int v0=vs ? ((a->v1-top)*vs+32768)>>16 : 512-top;
            int v1=vs ? ((a->v1-bottom)*vs+32768)>>16 : 512-bottom;
            p[0]=(Point){l.x,eye-top,l.d,left,v0};
            p[1]=(Point){r.x,eye-top,r.d,right,v0};
            p[2]=(Point){r.x,eye-bottom,r.d,right,v1};
            p[3]=(Point){l.x,eye-bottom,l.d,left,v1};
            polygon(p,page,light,240);
        }
    }
}

static void sprite(int x,int y,int id,int size,int z,int flash)
{
    Point p[12];
    setup(&p[0],x,y,z,0,0);
    int d=p[0].d, left=p[0].x-size/2;
    if (!tilt && (d<40 || left>d || left+size < -d)) return;
    for (int i=0;i<4;i++) {
        int right=i==1 || i==2;
        p[i].d=d;
        p[i].x=left+(right ? size : 0);
        p[i].y=eye-z-size/2+(i>=2 ? size : 0);
        p[i].u=right ? 252 : 0;
        p[i].v=i>=2 ? 252 : 0;
    }
    polygon(p,0x90+id,flash ? 0xffffff : 0x808080,241);
}

#ifdef TIDEWORKS_CAMPAIGN
/* Rotate a transparent blade assembly in the plane of a fan housing.
 * Keep each corner inside its own tile, and one unit in front of the wall. */
static void rotor(int x,int y,int south,int height)
{
    Point p[12];
    int angle=P->rotor*8;
    int cs=SINE[(angle+64)&255], sn=SINE[angle];
    for (int i=0;i<4;++i) {
        int u=i==1 || i==2 ? 1 : -1, v=i>=2 ? 1 : -1;
        int lateral=(u*cs-v*sn)*90>>8;
        int z=height-((v*cs+u*sn)*90>>8);
        setup(&p[i],x-(south ? lateral : 0),y+(south ? 0 : lateral),
              z,u>0 ? 252 : 0,v>0 ? 252 : 0);
    }
    polygon(p,0x98,0xaca58c,241);
}
#endif

static void draw(void)
{
    cx=JOB->view_x; cy=JOB->view_y; eye=JOB->view_z+112;
    int yaw=JOB->view_yaw;
    c=SINE[(yaw+64)&255]; s=SINE[yaw];
#ifdef TIDEWORKS_CAMPAIGN
    tilt=JOB->view_pitch;
    pcos=SINE[(tilt+64)&255]; psin=SINE[tilt&255];
#endif
    unsigned mask=JOB->leaves,considered=0;
    visible=packets=0;
    GP0=0x021b130b; GP0=0; GP0=(208<<16)|320;
    GP0=0xe4000000 | (207<<10) | 319;
    GP0=0xe2000318; /* 64x64 texture window */
    int ex=JOB->monster_x,ey=JOB->monster_y;
    int keyx=JOB->key_x,keyy=JOB->key_y,medx=JOB->med_x,medy=JOB->med_y;
    int tx=cx>>8,ty=cy>>8;
    for (int j=0;j<16;j++) {
        int y=j<ty ? j : 15+ty-j;
        for (int i=0;i<16;i++) {
            int x=i<tx ? i : 15+tx-i;
            Cell *cell=&CELLS[y][x];
            if (!(mask&cell->leaf)) continue;
            ++considered;
            int dx=256*x+128-cx,dy=256*y+128-cy;
            int d=(dx*c+dy*s)>>8;
            int margin=tilt ? 264 : 0;
            if (d < -184-margin || d+264+margin<mag((dy*c-dx*s)>>8)) continue;
            deck(cell->floor,x*256,y*256,d);
            deck(cell->roof,x*256,y*256,d);
            for (int k=0;k<4;k++) if (cell->wall[k])
                wall(cell->wall[k],(k>=2 ? x : y)*256,d);
            int deck_z=0;
#ifdef TIDEWORKS_CAMPAIGN
            if (P->stage==2) {
                deck_z=cell->floor->dist;
                if (y==3 && x==14 && cx<15*256-1) rotor(15*256-1,3*256+128,0,162);
                if (y==11 && x==12 && cy<12*256-1) rotor(12*256+128,12*256-1,1,256);
                if (P->hunter_hp && x==P->hunter_x>>8 && y==P->hunter_y>>8)
                    sprite(P->hunter_x,P->hunter_y,7,193,220,P->hunter_flash);
            } else if (P->stage==VAULT) {
                deck_z=cell->floor->dist;
                if (P->hunter_hp && x==P->hunter_x>>8 && y==P->hunter_y>>8)
                    sprite(P->hunter_x,P->hunter_y,7,224,120+deck_z,P->hunter_flash);
                if (P->guard_hp && x==GUARD_X>>8 && y==GUARD_Y>>8)
                    sprite(GUARD_X,GUARD_Y,7,224,GUARD_Z,P->guard_flash || P->charge>=39);
                if (!P->key && x==keyx>>8 && y==keyy>>8)
                    sprite(keyx,keyy,8,166,106+((SINE[(P->ticks*6)&255]*12)>>8),0);
                if (P->enemy_hp && x==ex>>8 && y==ey>>8)
                    sprite(ex,ey,7,224,120+deck_z,P->enemy_flash);
            } else
#endif
            if (!P->key && x==keyx>>8 && y==keyy>>8) sprite(keyx,keyy,8,160,90,0);
            if (!P->med && P->hp<100 && x==medx>>8 && y==medy>>8)
                sprite(medx,medy,9,136,68+deck_z,0);
            if (P->enemy_hp && x==ex>>8 && y==ey>>8
#ifdef TIDEWORKS_CAMPAIGN
                && P->stage!=VAULT
#endif
               )
                sprite(ex,ey,7,238,122,P->enemy_flash);
        }
    }
    GP0=0xe4000000 | (239<<10) | 319;
    JOB->considered=considered;
    JOB->drawn=visible;
    JOB->spans=packets;
}

__attribute__((section(".text.entry"),noreturn))
void boot(void)
{
    int indexed=0;
    for (;;) {
        uint32_t request=JOB->request;
        if (request==JOB->complete) {
            __asm__ volatile ("swi 0" ::: "memory");
            continue;
        }
        __asm__ volatile ("" ::: "memory");
#ifdef TIDEWORKS_CAMPAIGN
        if (indexed!=P->stage+1) { build_index(); indexed=P->stage+1; }
#else
        if (!indexed) { build_index(); indexed=1; }
#endif
        draw();
        __asm__ volatile ("" ::: "memory");
        JOB->complete=request;
    }
}
