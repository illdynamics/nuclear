#include "verified.h"
#include <assert.h>
#include <stddef.h>

static bool load(void *ctx, struct nd_boot *b) {
    b->profile_ok=b->metadata_ok=true;
    b->slot[0].healthy=b->slot[0].verified=true;
    return *(int*)ctx!=0;
}
static bool allowed(void *ctx, unsigned slot) { return *(int*)ctx>=2 && slot==0; }
static bool arm(void *ctx, unsigned seconds) { return seconds==30 && *(int*)ctx>=3; }
static bool menu(void *ctx) { return *(int*)ctx==3; }
int main(void) {
    struct nc_platform p={load,allowed,arm,NULL,NULL,menu};
    struct nc_event e={.menu=true};
    const enum nd_route routes[]={ND_PASS,ND_FALLBACK,ND_FALLBACK,ND_A};
    for (int i=0;i<4;i++) {
        assert(nc_verified(&p,&i,true,e)==ND_PASS);
        assert(nc_verified(&p,&i,false,e)==routes[i]);
        assert(nc_exit(&p,&i)==(i==3));
    }
    assert(nc_verified(NULL,NULL,false,e)==ND_PASS);
    assert(!nc_exit(NULL,NULL));
    return 0;
}
