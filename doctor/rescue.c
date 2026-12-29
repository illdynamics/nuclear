/* Host-only adapter. Simulated inputs never authorize real boot or storage. */
#include "nuclear.h"
#include <stdio.h>
#include <string.h>

int nd_console(void);
static bool spend(void *ptr, enum nd_request reason) {
    (void)reason;
    bool *token=ptr;
    if (!*token) return false;
    *token=false;
    return true;
}
static bool taps(void) {
    struct nd_gesture g={0};
    for (unsigned ms=0; ms<600; ms+=10) {
        bool up=(ms>=100 && ms<200) || (ms>=350 && ms<450);
        if (nd_sample(&g,ms,up?ND_UP:ND_RELEASED)) return true;
    }
    return false;
}
int main(int argc, char **argv) {
    if (argc!=2) return 2;
    const char *s=argv[1];
    struct nd_boot b={.profile_ok=true,.metadata_ok=true,.shortcut_enabled=true,
                      .slot={{true,true},{true,true}}};
    struct nc_event e={0};
    bool token=true;
    if (!strcmp(s,"menu")) e.menu=true;
    else if (!strcmp(s,"shortcut")) e.shortcut=taps();
    else if (!strcmp(s,"once")) e.one_shot=true;
    else if (!strcmp(s,"failures")) {
        e.normal_retries_exhausted=true;
        e.failed_normal_starts=3;
    } else if (!strcmp(s,"bad-a")) {
        e.menu=true;
        b.slot[0].verified=false;
    } else if (!strcmp(s,"bad-both")) {
        e.menu=true;
        b.slot[0].verified=b.slot[1].verified=false;
    } else if (!strcmp(s,"vendor")) {
        e.menu=b.vendor_requested=true;
    } else return 2;
    enum nd_route r=nc_recovery(&b,e,spend,NULL,&token);
    const char *names[]={"pass","fallback","A","B"};
    fprintf(stderr,"NUCLEAR lab | simulated route %s\n",names[r]);
    if (r==ND_A || r==ND_B) return nd_console();
    return r==ND_PASS ? 0 : 3;
}
