#ifndef NUXEL_DOCTOR_STATE_H
#define NUXEL_DOCTOR_STATE_H

/* Generic, bounded recovery-state records. Two redundant fixed-size slots
 * carry duplicate records so a torn or corrupted write leaves a valid copy.
 * The checksum detects corruption,
 * not a hostile writer.  Authenticity requires the platform verifier
 * (verified.h), which is a separate trust interface. */
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

#define ND_STATE_MAGIC   0x4E445354u /* "NDST" */
#define ND_STATE_VERSION 1u
#define ND_STATE_BYTES   256u         /* one record, including checksum */
#define ND_SLOTS         2u

/* Host representation. Never use native object bytes for persistence. */
struct nd_state {
    uint32_t magic;            /* ND_STATE_MAGIC */
    uint32_t version;          /* ND_STATE_VERSION */
    uint32_t generation;       /* monotonic; a higher valid generation wins */
    uint32_t flags;            /* bit0: update in progress (torn write intent) */
    uint32_t preferred;        /* last known good slot: 0=A 1=B */
    uint32_t trial;            /* 0=none 1=A 2=B */
    uint32_t tries;            /* remaining attempts for the trial slot (0..2) */
    uint32_t rollback_floor;   /* minimum accepted generation of an image */
    uint32_t image_digest[8];  /* 256-bit digest of the selected image set */
    uint8_t  reserved[188u];
    uint32_t checksum;         /* FNV-1a over all preceding bytes */
};

_Static_assert(sizeof(struct nd_state) == ND_STATE_BYTES, "record size");
_Static_assert(offsetof(struct nd_state, checksum) == ND_STATE_BYTES - 4u,
               "checksum placement");

enum nd_state_result {
    ND_STATE_OK = 0,          /* a valid. committed record was selected */
    ND_STATE_UPDATE_PENDING,  /* selected record flags an interrupted update */
    ND_STATE_EMPTY,           /* neither slot holds a record */
    ND_STATE_CORRUPT          /* no slot holds a complete valid record */
};

/* Pure transitions on authenticated state. expected is the current generation.
 * verified and confirmed come only from the platform trust adapter. */
enum nd_action { ND_PREPARE, ND_STAGE, ND_SPEND, ND_CONFIRM, ND_CANCEL };
bool nd_state_step(const struct nd_state *,enum nd_action,uint32_t expected,
                   bool verified,bool confirmed,struct nd_state *out);
/* Canonical little-endian v1 image. The output must be separate. */
bool nd_state_write(const struct nd_state *,uint8_t *,size_t);
/* Legacy in-memory normalization. */
void nd_state_encode(struct nd_state *record);

/* Decode one record image. Returns true only when the bytes are exactly
 * ND_STATE_BYTES, magic and version match, flags are known, the checksum
 * matches, and the counters stay within their documented bounds. */
bool nd_state_decode(const void *bytes, size_t len, struct nd_state *out);

/* Choose the best valid record from two fixed-size slot images. A higher
 * generation wins; an equal generation with a conflict is rejected as
 * corrupt rather than picking arbitrarily. Returns the selection result and
 * fills `out` for ND_STATE_OK / ND_STATE_UPDATE_PENDING. */
enum nd_state_result nd_state_select(const void *slot_a, size_t len_a,
                                     const void *slot_b, size_t len_b,
                                     struct nd_state *out);

/* Validate selector acceptance rules independently of disk state. */
bool nd_state_valid(const struct nd_state *record);
#endif
