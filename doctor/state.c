#include "state.h"

/* No libc: freestanding targets need no memcpy/memcmp symbols. */
static void copy_bytes(void *dst, const void *src, size_t n) {
    uint8_t *d = (uint8_t *)dst;
    const uint8_t *s = (const uint8_t *)src;
    for (size_t i = 0; i < n; ++i) d[i] = s[i];
}
static bool equal_bytes(const void *a, const void *b, size_t n) {
    const uint8_t *x = (const uint8_t *)a, *y = (const uint8_t *)b;
    for (size_t i = 0; i < n; ++i) if (x[i] != y[i]) return false;
    return true;
}

#define ND_FLAG_UPDATE_PENDING 1u

static uint32_t fnv1a(const uint8_t *data, size_t len) {
    uint32_t h = 2166136261u;
    for (size_t i = 0; i < len; ++i) {
        h ^= data[i];
        h *= 16777619u;
    }
    return h;
}

void nd_state_encode(struct nd_state *record) {
    if (!record) return;
    record->magic = ND_STATE_MAGIC;
    record->version = ND_STATE_VERSION;
    record->checksum = 0;
    record->checksum = fnv1a((const uint8_t *)record,
                             offsetof(struct nd_state, checksum));
}

static uint32_t stored_checksum(const struct nd_state *record) {
    /* The checksum field is the last four bytes in the wire image. */
    return record->checksum;
}

bool nd_state_valid(const struct nd_state *record) {
    if (!record) return false;
    if (record->flags & ~ND_FLAG_UPDATE_PENDING) return false;
    if (record->preferred > 1u) return false;
    if (record->trial > 2u) return false;
    if (record->tries > 2u) return false;
    if (record->trial == 0u && record->tries != 0u) return false;
    if (record->trial != 0u && record->trial == record->preferred + 1u) return false;
    return true;
}

bool nd_state_decode(const void *bytes, size_t len, struct nd_state *out) {
    if (!bytes || !out || len != ND_STATE_BYTES) return false;
    struct nd_state copy;
    copy_bytes(&copy, bytes, ND_STATE_BYTES);
    if (copy.magic != ND_STATE_MAGIC || copy.version != ND_STATE_VERSION)
        return false;
    uint32_t want = fnv1a((const uint8_t *)&copy,
                          offsetof(struct nd_state, checksum));
    if (stored_checksum(&copy) != want) return false;
    if (!nd_state_valid(&copy)) return false;
    /* The update-pending flag is a committed intent, not a valid state;
     * only an explicit commit clears it. */
    *out = copy;
    return true;
}

enum nd_state_result nd_state_select(const void *slot_a, size_t len_a,
                                     const void *slot_b, size_t len_b,
                                     struct nd_state *out) {
    struct nd_state a, b;
    bool a_ok = nd_state_decode(slot_a, len_a, &a);
    bool b_ok = nd_state_decode(slot_b, len_b, &b);
    if (!a_ok && !b_ok) {
        bool any_bytes = false;
        if (slot_a && len_a) {
            for (size_t i = 0; i < len_a; ++i)
                if (((const uint8_t *)slot_a)[i]) { any_bytes = true; break; }
        }
        if (slot_b && len_b) {
            for (size_t i = 0; i < len_b; ++i)
                if (((const uint8_t *)slot_b)[i]) { any_bytes = true; break; }
        }
        return any_bytes ? ND_STATE_CORRUPT : ND_STATE_EMPTY;
    }
    const struct nd_state *best;
    if (a_ok && b_ok) {
        if (a.generation != b.generation) {
            best = a.generation > b.generation ? &a : &b;
        } else {
            /* Equal generation must agree byte-for-byte (excluding the
             * checksum, already verified). Otherwise the state conflicts. */
            if (!equal_bytes(a.image_digest, b.image_digest, sizeof a.image_digest) ||
                a.preferred != b.preferred || a.trial != b.trial ||
                a.tries != b.tries || a.rollback_floor != b.rollback_floor ||
                a.flags != b.flags)
                return ND_STATE_CORRUPT;
            best = &a;
        }
    } else {
        best = a_ok ? &a : &b;
    }
    if (out) *out = *best;
    if (best->flags & ND_FLAG_UPDATE_PENDING) return ND_STATE_UPDATE_PENDING;
    return ND_STATE_OK;
}
