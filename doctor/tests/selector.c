/* Independent safety-contract checker for the selector over its input space.
 * It does not predict the exact route (that would mirror the implementation);
 * it asserts the properties any correct selector must satisfy. */
#include "doctor.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

enum oracle_request { O_PASS, O_MENU, O_SHORTCUT, O_ONCE, O_FAILURE };

static struct nd_boot make(unsigned mask, unsigned req, unsigned pref,
                           unsigned trial, unsigned tries) {
    struct nd_boot b;
    memset(&b, 0, sizeof b);
    b.profile_ok = (mask & 1) != 0;
    b.metadata_ok = (mask & 2) != 0;
    b.vendor_requested = (mask & 4) != 0;
    b.shortcut_enabled = (mask & 8) != 0;
    b.once_consumed = (mask & 16) != 0;
    b.failure_budget_consumed = (mask & 32) != 0;
    b.request = (enum nd_request)req;
    b.slot[0].verified = (mask & 64) != 0;
    b.slot[0].healthy  = (mask & 128) != 0;
    b.slot[1].verified = (mask & 256) != 0;
    b.slot[1].healthy  = (mask & 512) != 0;
    b.preferred = pref;
    b.trial = trial;
    b.tries = tries;
    return b;
}

static bool any_verified_healthy(const struct nd_boot *b) {
    for (int i = 0; i < 2; ++i)
        if (b->slot[i].verified && b->slot[i].healthy) return true;
    return false;
}
static bool trial_available(const struct nd_boot *b) {
    if (!b->trial || b->trial > 2 || b->preferred > 1) return false;
    unsigned i = b->trial - 1u;
    const struct nd_slot *good = &b->slot[b->preferred];
    /* A trial needs a verified healthy known-good, a verified unprovisioned
       candidate, bounded attempts, and a candidate that is not preferred. */
    return b->tries > 0 && good->verified && good->healthy &&
           b->slot[i].verified && !b->slot[i].healthy;
}

static bool reserve_false(void *c, unsigned s, unsigned r) {
    (void)c; (void)s; (void)r; return false;
}
static bool reserve_true(void *c, unsigned s, unsigned r) {
    (void)c; (void)s; (void)r; return true;
}

int main(void) {
    unsigned total = 0, selected = 0, fallback = 0;
    for (unsigned mask = 0; mask < 4096u; ++mask) {
        /* Only flags 0..11 are meaningful; bits 12+ are always zero. */
        if (mask > 4095u) break;
        for (unsigned req = 0; req < 5; ++req) {
            for (unsigned pref = 0; pref < 3; ++pref) {
                for (unsigned trial = 0; trial < 4; ++trial) {
                    for (unsigned tries = 0; tries < 4; ++tries) {
                        struct nd_boot b = make(mask, req, pref, trial, tries);
                        struct nd_boot copy = b;
                        enum nd_route r = nd_select(&b, reserve_true, NULL);
                        assert(memcmp(&copy, &b, sizeof b) == 0); /* pure */
                        enum oracle_request oreq = (enum oracle_request)req;

                        /* 1. No unauthorized trigger leaves normal boot. */
                        bool ask = (oreq == O_MENU) ||
                                   (oreq == O_SHORTCUT && b.shortcut_enabled) ||
                                   (oreq == O_ONCE && b.once_consumed) ||
                                   (oreq == O_FAILURE && b.failure_budget_consumed);
                        if (!ask || !b.profile_ok || b.vendor_requested) {
                            assert(r == ND_PASS);
                            total++;
                            continue;
                        }
                        /* 2. A triggered request never returns to normal boot. */
                        assert(r == ND_A || r == ND_B || r == ND_FALLBACK);
                        if (r == ND_FALLBACK) fallback++;
                        /* 3. A metadata/state error must fail closed. */
                        bool bad_state = !b.metadata_ok;
                        if (bad_state) {
                            assert(r == ND_FALLBACK);
                            total++;
                            continue;
                        }
                        /* 3b. A trial must never name the preferred slot. */
                        if (b.trial && b.trial == b.preferred + 1) {
                            assert(r == ND_FALLBACK);
                            total++;
                            continue;
                        }
                        /* A trial index beyond the two slots is invalid state
                           and must fail closed before any slot is indexed. */
                        if (b.trial > 2) {
                            assert(r == ND_FALLBACK);
                            total++;
                            continue;
                        }
                        /* 3c. A healthy candidate can never be a valid trial. */
                        if (b.trial && b.slot[b.trial - 1].healthy) {
                            assert(r == ND_FALLBACK);
                            total++;
                            continue;
                        }
                        /* 3d. Any TRIAL selection needs a verified, healthy
                           known-good anchor and a verified, unprovisioned
                           candidate. (A trial slot may still never be returned
                           as a trial if these do not hold.) */
                        if (b.trial) {
                            unsigned i = b.trial - 1;
                            bool is_trial = (r == (i ? ND_B : ND_A)) && b.tries;
                            if (is_trial)
                                assert(b.slot[b.preferred].verified &&
                                       b.slot[b.preferred].healthy &&
                                       b.slot[i].verified &&
                                       !b.slot[i].healthy);
                        }
                        /* 4. Any selected slot is verified and healthy, except
                           an explicitly-requested trial candidate (verified,
                           unprovisioned) guarded by clause 3d. */
                        if (r == ND_A || r == ND_B) {
                            unsigned i = r == ND_B;
                            bool trial_slot = b.trial && b.tries && i + 1 == b.trial;
                            if (!trial_slot)
                                assert(b.slot[i].verified && b.slot[i].healthy);
                            /* A trial may never name the preferred slot. */
                            assert(!(b.trial && i + 1 == b.trial && i == b.preferred));
                            if (b.trial && i + 1 == b.trial)
                                assert(trial_available(&b));
                            selected++;
                        }
                        /* 5. With no trial and no valid slot, fall back. */
                        if (!b.trial && !any_verified_healthy(&b))
                            assert(r == ND_FALLBACK);
                        /* 6. A trial cannot be chosen over a healthy known-good
                              unless reserve is invoked and returns true. */
                        if (b.trial && !trial_available(&b) && any_verified_healthy(&b))
                            assert(r != ND_A || b.trial != 1);
                        total++;
                    }
                }
            }
        }
    }
    /* Explicit reserve semantics. */
    struct nd_boot t = {.profile_ok = true, .metadata_ok = true, .request = ND_MENU,
                        .slot = {{true, true}, {true, false}}, .preferred = 0,
                        .trial = 2, .tries = 1};
    /* With reserve null, trials are skipped and known-good is returned. */
    assert(nd_select(&t, NULL, NULL) == ND_A);
    assert(nd_select(&t, reserve_false, NULL) == ND_A);
    /* A successful reservation selects the candidate slot. */
    assert(nd_select(&t, reserve_true, NULL) == ND_B);
    /* An unverified candidate is never selected. */
    t.slot[1].verified = false;
    assert(nd_select(&t, reserve_true, NULL) == ND_A);
    /* Null state never crashes. */
    assert(nd_select(NULL, NULL, NULL) == ND_PASS);
    printf("%u selector safety-contract combinations checked (%u selections, %u fallbacks)\n",
           total, selected, fallback);
    return 0;
}
