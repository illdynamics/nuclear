#include "doctor.h"
bool nd_sample(struct nd_gesture *g, uint32_t t, enum nd_key k) {
    if (!g || g->done) return false;
    if (t > 3000 || (g->started && (t < g->last || t-g->last > 50)) ||
        (k != ND_RELEASED && k != ND_UP) ||
        (!g->started && (k != ND_RELEASED || t > 50))) {
        g->done = true;
        return false;
    }
    g->started = true;
    g->last = t;
    uint32_t dt = t-g->changed;
    bool held = (g->phase & 1u) != 0;
    if ((held && dt > 600) || (g->phase == 2 && dt > 500)) {
        g->done = true;
        return false;
    }
    if ((k == ND_UP) == held) return false;
    if (dt < (held ? 60u : 80u)) {
        g->done = true;
        return false;
    }
    g->changed = t;
    if (++g->phase == 4) {
        g->done = true;
        return true;
    }
    return false;
}

enum nd_route nd_select(const struct nd_boot *b, nd_reserve reserve, void *ctx) {
    if (!b || b->vendor_requested || !b->profile_ok) return ND_PASS;
    switch (b->request) {
    case ND_MENU: break;
    case ND_SHORTCUT: if (!b->shortcut_enabled) return ND_PASS; break;
    case ND_ONCE: if (!b->once_consumed) return ND_PASS; break;
    case ND_FAILURE: if (!b->failure_budget_consumed) return ND_PASS; break;
    default: return ND_PASS;
    }
    if (!b->metadata_ok || b->preferred > 1 || b->trial > 2 ||
        b->tries > 2 || (!b->trial && b->tries) ||
        b->trial == b->preferred+1) return ND_FALLBACK;
    unsigned p = b->preferred;
    const struct nd_slot *good = &b->slot[p];
    if (b->trial) {
        unsigned i = b->trial-1;
        if (!good->verified || !good->healthy || b->slot[i].healthy)
            return ND_FALLBACK;
        if (b->tries && b->slot[i].verified && reserve &&
            reserve(ctx, i, b->tries-1)) return i ? ND_B : ND_A;
    }
    for (unsigned j=0; j<2; ++j, p^=1u)
        if (b->slot[p].healthy && b->slot[p].verified)
            return p ? ND_B : ND_A;
    return ND_FALLBACK;
}
