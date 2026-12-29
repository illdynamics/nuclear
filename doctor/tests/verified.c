#include "verified.h"
#include <assert.h>
#include <stddef.h>

static bool load(void *ctx, struct nd_boot *b) {
    b->profile_ok=b->metadata_ok=true;
    b->slot[0].healthy=b->slot[0].verified=true;
    return *(int*)ctx!=0;
}
static bool allowed(void *ctx, unsigned slot) { return *(int*)ctx>=2 && slot==0; }
static bool arm(void *ctx, unsigned seconds) { (void)ctx; return seconds==30; }
static bool menu(void *ctx) { return *(int*)ctx==3; }
static bool arm_no(void *ctx, unsigned seconds) { (void)ctx; (void)seconds; return false; }
int main(void) {
    struct nc_platform p={load,allowed,arm,NULL,NULL,menu};
    struct nc_event e={.menu=true};
    /* ctx 0: load fails -> PASS; 1: slot not allowed -> FALLBACK;
       2 and 3: allowed + armed -> A. */
    const enum nd_route routes[]={ND_PASS,ND_FALLBACK,ND_A,ND_A};
    for (int i=0;i<4;i++) {
        assert(nc_verified(&p,&i,true,e)==ND_PASS);
        assert(nc_verified(&p,&i,false,e)==routes[i]);
        assert(nc_exit(&p,&i)==(i==3));
    }
    assert(nc_verified(NULL,NULL,false,e)==ND_PASS);
    assert(!nc_exit(NULL,NULL));
    /* Rollback floor: image_allowed=false must prevent selecting that slot
       even when it is verified+healthy in metadata and the watchdog arms. */
    for (int ctx=1; ctx<=1; ++ctx)
        assert(nc_verified(&p,&ctx,false,(struct nc_event){.menu=true})==ND_FALLBACK);
    /* A refused watchdog arm must fall back. */
    struct nc_platform p2={load,allowed,arm_no,NULL,NULL,menu};
    assert(nc_verified(&p2,(void*)&(int){2},false,e)==ND_FALLBACK);
    return 0;
}
