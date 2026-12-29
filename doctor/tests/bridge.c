#include "nuclear.h"
#include <stddef.h>
#include <assert.h>
static bool spend(void *context, enum nd_request req) {
    unsigned *count=context;
    assert(req==ND_ONCE || req==ND_FAILURE);
    if (!*count) return false;
    --*count;
    return true;
}
int main(void) {
    struct nd_boot b={.profile_ok=true,.metadata_ok=true,.slot={{true,true}},
                      .request=ND_ONCE,.once_consumed=true};
    struct nc_event e={0};
    unsigned budget=1;
    assert(nc_recovery(&b,e,spend,NULL,&budget)==ND_PASS);
    e.normal_retries_exhausted=true;
    e.failed_normal_starts=2;
    assert(nc_recovery(&b,e,spend,NULL,&budget)==ND_PASS && budget==1);
    e.failed_normal_starts=3;
    b.vendor_requested=true;
    assert(nc_recovery(&b,e,spend,NULL,&budget)==ND_PASS && budget==1);
    b.vendor_requested=false;
    assert(nc_recovery(&b,e,spend,NULL,&budget)==ND_A && budget==0);
    assert(nc_recovery(&b,e,spend,NULL,&budget)==ND_PASS);
    e.one_shot=true;
    assert(nc_recovery(&b,e,NULL,NULL,NULL)==ND_PASS);
    budget=1;
    assert(nc_recovery(&b,e,spend,NULL,&budget)==ND_A && budget==0);
    assert(nc_recovery(&b,e,spend,NULL,&budget)==ND_PASS);
    return 0;
}
