#include "nuclear.h"

enum nd_route nc_recovery(const struct nd_boot *state, struct nc_event e,
                          nc_consume consume, nd_reserve reserve, void *ctx) {
    if (!state || !state->profile_ok || state->vendor_requested) return ND_PASS;
    struct nd_boot b = *state;
    b.request = ND_NONE;
    b.once_consumed = b.failure_budget_consumed = false;
    if (e.menu) b.request = ND_MENU;
    else if (e.shortcut && b.shortcut_enabled) b.request = ND_SHORTCUT;
    else if (e.one_shot && b.metadata_ok && consume && consume(ctx, ND_ONCE)) {
        b.request = ND_ONCE;
        b.once_consumed = true;
    } else if (e.normal_retries_exhausted && e.failed_normal_starts >= 3 &&
               b.metadata_ok && consume && consume(ctx, ND_FAILURE)) {
        b.request = ND_FAILURE;
        b.failure_budget_consumed = true;
    }
    return nd_select(&b, reserve, ctx);
}
