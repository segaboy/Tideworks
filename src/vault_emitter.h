/* SPDX-License-Identifier: GPL-2.0-only
 * Vault induction projector. The ARM issues flat GP0 strips in screen space.
 * Each pair of endpoints is exclusive on the right and at the bottom.
 */
static void vault_strip(int x,int y,int l,int r,int top,int L,int R,int bottom,
                        unsigned color)
{
    GP0=0x28000000 | color;
    GP0=xy(x+l,y+top); GP0=xy(x+r,y+top);
    GP0=xy(x+L,y+bottom); GP0=xy(x+R,y+bottom);
}

static void vault_emitter(const PlayState *p)
{
    enum {
        brass=RGB(183,102,38), bronze=RGB(95,46,26), glint=RGB(255,233,142),
        blue=RGB(42,75,99), metal=RGB(78,128,149), edge=RGB(153,203,204),
        deep=RGB(13,34,52), seam=RGB(5,13,22), aqua=RGB(9,132,138)
    };
    /* ARM60 only has unsigned byte loads. Retain negative offsets as words. */
    static const int sway[8]={0,2,3,2,0,-2,-3,-2};
    int walking=(p->last_keys&15) && p->grounded;
    int x=160+(walking ? sway[p->ticks&7] : 0);
    int kick=p->flash==2 ? 6 : p->flash ? 4 : p->cooldown==3 ? 2 : 0;
    int y=163+kick+(walking ? (sway[p->ticks&3]>>1) : !p->grounded ? 2 : 0);
    unsigned charge=p->flash ? WHITE : p->cooldown ? GOLD : CYAN;

    /* Clip the near end of the casing at the status panel. */
    GP0=0xe4000000 | (207<<10) | 319;
    /* Two receding copper conductors flank a bevelled steel spine.
     * Reflect the side strips around the central channel. */
    for (int side=-1;side<=1;side+=2) {
#define FLANK(a,b,t,c,d,h,col) vault_strip(x,y,side*(a),side*(b),t,side*(c),side*(d),h,col)
        FLANK(0,11,2,0,34,47,seam);
        FLANK(8,16,11,18,44,47,seam);
        FLANK(13,22,18,29,50,47,seam);
        FLANK(18,22,20,34,46,47,deep);
        FLANK(17,21,20,32,39,47,blue);
        FLANK(18,20,20,34,36,47,metal);
        FLANK(17,20,24,29,34,47,bronze);
        FLANK(18,20,24,30,34,47,brass);
        FLANK(18,19,24,30,31,47,GOLD);
        /* Curved cooling fins on the outside of the housing. */
        for (int i=0;i<3;++i) {
            int a=21+i*3, t=28+i*5;
            FLANK(a,a+7,t,a+2,a+10,t+4,seam);
            FLANK(a,a+7,t,a+1,a+8,t+2,side<0 ? metal : blue);
            FLANK(a,a+3,t,a+1,a+4,t+1,edge);
        }
        FLANK(8,15,13,19,36,47,bronze);
        FLANK(10,14,13,22,34,47,brass);
        FLANK(12,13,13,26,29,47,GOLD);
        FLANK(12,13,13,25,26,47,glint);
        /* Pulsing glass rails framed by copper. */
        FLANK(14,19,18,25,35,45,seam);
        FLANK(15,18,19,26,33,45,aqua);
        FLANK(15,17,19,26,30,45,charge);
        for (int i=0;i<4;++i) {
            int a=14+i*3, t=19+i*6;
            FLANK(a,a+7,t,a+1,a+8,t+2,deep);
            FLANK(a,a+6,t,a,a+7,t+1,metal);
        }
#undef FLANK
    }

    /* The distant collector, three ridges and the lit slot. */
#define PLATE(a,b,t,c,d,h,col) vault_strip(x,y,a,b,t,c,d,h,col)
    PLATE(-7,7,0,-11,11,4,seam);
    PLATE(-6,6,1,-9,9,4,edge);
    PLATE(-10,10,4,-17,17,27,seam);
    PLATE(-9,9,4,-14,14,26,blue);
    PLATE(-8,-5,4,-13,-9,26,metal);
    PLATE(-5,5,4,-8,8,26,deep);
    rect(x-5,y+2,10,2,charge);
    for (int i=0;i<3;++i) {
        int a=9+i*2, t=6+i*5;
        PLATE(-a,a,t,-a-1,a+1,t+4,seam);
        PLATE(-a,a,t,-a-1,a+1,t+2,metal);
        rect(x-a,y+t,2*a-3,1,edge);
        rect(x-3,y+t,6,3,seam);
    }
    rect(x-1,y+5,2,16,charge);
    rect(x-1,y+6+((p->ticks&7)<<1),2,2,WHITE);

    /* Faceted near end with an inset enamel monitor badge. */
    PLATE(-12,12,19,-20,20,26,seam);
    PLATE(-20,20,26,-26,26,47,seam);
    PLATE(-11,11,20,-18,18,26,edge);
    PLATE(-18,18,26,-24,24,47,blue);
    PLATE(-11,11,21,-17,17,26,metal);
    PLATE(-17,-11,26,-21,-12,47,metal);
    PLATE(11,17,26,12,21,47,deep);
    PLATE(-10,10,22,-13,13,47,seam);
    PLATE(-9,9,23,-11,11,47,bronze);
    PLATE(-8,8,23,-9,9,47,brass);
    rect(x-8,y+23,16,1,glint);
    rect(x-7,y+24,14,14,seam);
    rect(x-6,y+25,12,12,deep);
    /* AST-0002, Dean Howell and contributing authors. These runs
     * reproduce the 9x11 grid in art/monitor.pbm at native resolution. */
    int u=x-4, v=y+25;
    rect(u+1,v,7,1,charge);
    rect(u,v+1,1,8,charge); rect(u+8,v+1,1,8,charge);
    rect(u+1,v+1,1,1,charge); rect(u+7,v+1,1,1,charge);
    rect(u+3,v+3,4,1,charge); rect(u+2,v+4,2,2,charge);
    rect(u+3,v+6,4,1,charge);
    rect(u+1,v+8,7,1,charge); rect(u+3,v+9,3,1,charge);
    rect(u+1,v+10,7,1,charge);
    for (int i=-1;i<=1;i+=2) {
        rect(x+15*i-1,y+28,3,3,seam);
        rect(x+15*i-1,y+28,2,1,PALE);
        for (int j=0;j<3;++j) rect(x+(16+j)*i-2,y+33+4*j,5,2,seam);
    }
    rect(x-6,y+39,12,3,seam);
    for (int i=0;i<5;++i) rect(x-5+2*i,y+40,1,1,i<5-p->cooldown ? CYAN : RAIL);
    if (p->flash) {
        /* A short additive halo, an expanding star and a hot core. */
        int f=p->flash, t=1-2*f;
        GP0=0xe1000020;
        GP0=0x62000000 | RGB(4,28,40); GP0=xy(x-6*f,y+t-2); GP0=xy(12*f,6);
        GP0=0x62000000 | RGB(8,44,48); GP0=xy(x-4*f,y+t-4); GP0=xy(8*f,10);
        page();
        PLATE(-1,1,t-4*f,-5,5,t+2,CYAN);
        PLATE(-5,5,t+2,-1,1,t+7,CYAN);
        rect(x-8*f,y+t,16*f,2,CYAN);
        rect(x-4*f,y+t+1,8*f,1,WHITE);
        rect(x-2,y+t-2,4,6,WHITE);
        rect(x-1,y+t-3*f,2,6*f,WHITE);
        rect(x-6*f,y+t-4,2,2,GOLD);
        rect(x+5*f,y+t-3,2,1,GOLD);
    }
#undef PLATE
    GP0=0xe4000000 | (239<<10) | 319;
}
