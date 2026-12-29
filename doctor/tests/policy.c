#include "doctor.h"
#include <assert.h>
#include <stdio.h>
static int calls;
static bool save(void *ctx,unsigned i,unsigned n) {
    (void)ctx;
    assert(i==1 && n==1);
    ++calls;
    return true;
}
static bool fail(void *ctx,unsigned i,unsigned n) {
    save(ctx,i,n);
    return false;
}
static int gesture(int start, int hold, int gap, int other, int skip) {
    struct nd_gesture g={0};
    int count=0;
    for(int t=0;t<=3200;t+=10) {
        if (t==skip) t+=60;
        int x=t-start;
        bool up=(x>=0 && x<hold) || (x>=hold+gap && x<2*hold+gap);
        count+=nd_sample(&g,t,t==other?ND_OTHER:up?ND_UP:ND_RELEASED);
    }
    return count;
}
int main(void) {
    assert(gesture(100,100,150,-1,-1)==1);
    assert(gesture(80,60,80,-1,-1)==1);
    assert(gesture(100,600,500,-1,-1)==1);
    assert(!gesture(0,100,100,-1,-1));
    assert(!gesture(100,50,100,-1,-1));
    assert(!gesture(100,610,100,-1,-1));
    assert(!gesture(100,100,510,-1,-1));
    assert(!gesture(100,100,70,-1,-1));
    assert(!gesture(100,100,100,150,-1));
    assert(!gesture(100,100,100,-1,150));
    assert(!gesture(2800,100,100,-1,-1));
    struct nd_boot b={.profile_ok=true,.metadata_ok=true,.request=ND_MENU,
        .slot={{true,true},{true,false}},.trial=2,.tries=2};
    assert(nd_select(&b,save,NULL)==ND_B && calls==1);
    assert(nd_select(&b,fail,NULL)==ND_A && calls==2);
    b.tries=0;
    assert(nd_select(&b,save,NULL)==ND_A && calls==2);
    b.trial=0;
    b.slot[0].verified=false;
    b.slot[1].healthy=true;
    assert(nd_select(&b,NULL,NULL)==ND_B);
    unsigned total=0;
    for(unsigned m=0;m<1024;m++)
    for(unsigned req=0;req<6;req++)
    for(unsigned pref=0;pref<3;pref++)
    for(unsigned tr=0;tr<4;tr++)
    for(unsigned n=0;n<4;n++) {
        struct nd_boot x={m&1,m&2,m&4,m&8,m&16,m&32,req,
            {{m&64,m&128},{m&256,m&512}},pref,tr,n};
        enum nd_route r=nd_select(&x,NULL,NULL);
        bool ask=req==1 || (req==2 && (m&8)) || (req==3 && (m&16)) ||
            (req==4 && (m&32));
        if (!(m&1) || (m&4) || !ask) assert(r==ND_PASS);
        else if (!(m&2) || pref>1 || tr>2 || n>2 || (!tr && n) || tr==pref+1)
            assert(r==ND_FALLBACK);
        if (r==ND_A || r==ND_B) {
            unsigned i=r==ND_B;
            assert(x.slot[i].verified && x.slot[i].healthy && tr!=i+1);
        }
        total++;
    }
    printf("%u selector combinations plus gesture and trial tests passed\n",total);
}
