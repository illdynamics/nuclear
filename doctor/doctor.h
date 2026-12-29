#ifndef NUXEL_DOCTOR_H
#define NUXEL_DOCTOR_H
#include <stdbool.h>
#include <stdint.h>

/* Zero-initialize once at menu opening. Input is a debounced physical
 * level, sampled every <=50 ms. The caller owns clock and key drivers. */
enum nd_key { ND_RELEASED, ND_UP, ND_OTHER };
struct nd_gesture {
    uint32_t last, changed;
    unsigned phase;
    bool started, done;
};
bool nd_sample(struct nd_gesture *, uint32_t menu_ms, enum nd_key);
enum nd_request { ND_NONE, ND_MENU, ND_SHORTCUT, ND_ONCE, ND_FAILURE };
enum nd_route { ND_PASS, ND_FALLBACK, ND_A, ND_B };
struct nd_slot {
    bool verified; /* complete, board-bound and allowed by live rollback policy */
    bool healthy;
};
struct nd_boot {
    bool profile_ok, metadata_ok, vendor_requested;
    bool shortcut_enabled, once_consumed, failure_budget_consumed;
    enum nd_request request;
    struct nd_slot slot[2];
    unsigned preferred; /* last known good, 0=A 1=B */
    unsigned trial; /* 0=none 1=A 2=B */
    unsigned tries;
};
typedef bool (*nd_reserve)(void *ctx, unsigned slot, unsigned remaining);
enum nd_route nd_select(const struct nd_boot *, nd_reserve, void *);
#endif
