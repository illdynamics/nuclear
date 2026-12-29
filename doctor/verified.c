#include "verified.h"

enum nd_route nc_verified(const struct nc_platform *p, void *ctx, bool oem,
                          struct nc_event event) {
    if (oem || !(event.menu || event.shortcut || event.one_shot ||
        (event.normal_retries_exhausted && event.failed_normal_starts >= 3))) return ND_PASS;
    struct nd_boot b = {0};
    if (!p || !p->load_authenticated || !p->image_allowed || !p->arm_watchdog ||
        !p->load_authenticated(ctx, &b) || !b.profile_ok || b.vendor_requested)
        return ND_PASS;
    if (!b.metadata_ok) return ND_FALLBACK;
    for (unsigned i=0; i<2; ++i)
        b.slot[i].verified = b.slot[i].verified && p->image_allowed(ctx, i);
    enum nd_route route = nc_recovery(&b, event, p->consume, p->reserve, ctx);
    if ((route == ND_A || route == ND_B) && !p->arm_watchdog(ctx, 30))
        return ND_FALLBACK;
    return route;
}

bool nc_exit(const struct nc_platform *p, void *ctx) {
    return p && p->return_verified_menu && p->return_verified_menu(ctx);
}
