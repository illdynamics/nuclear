/* Generic recovery-state integrity and power-loss interruption simulation. */
#include "state.h"
#include "supervisor.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static void fill(struct nd_state *s, uint32_t gen, uint32_t pref,
                 uint32_t trial, uint32_t tries) {
    memset(s, 0, sizeof *s);
    s->magic = ND_STATE_MAGIC;
    s->version = ND_STATE_VERSION;
    s->generation = gen;
    s->preferred = pref;
    s->trial = trial;
    s->tries = tries;
    s->rollback_floor = gen;
    for (int i = 0; i < 8; ++i) s->image_digest[i] = (uint32_t)(gen * 31u + (uint32_t)i);
}

static void ser(struct nd_state *s, uint8_t out[ND_STATE_BYTES]) {
    nd_state_encode(s);
    if (nd_state_valid(s)) {
        assert(nd_state_write(s,out,ND_STATE_BYTES));
    } else {
        /* Invalid logical states cannot be serialized by the public writer. */
        assert(!nd_state_write(s,out,ND_STATE_BYTES));
        /* Still test the reader against a correctly checksummed invalid image. */
        const uint32_t fields[]={s->magic,s->version,s->generation,s->flags,s->preferred,
            s->trial,s->tries,s->rollback_floor};
        memset(out,0,ND_STATE_BYTES);
        for (unsigned i=0;i<32;i++) out[i]=(uint8_t)(fields[i/4]>>(8*(i%4)));
        uint32_t sum=2166136261u;
        for (unsigned i=0;i<252;i++) sum=(sum^out[i])*16777619u;
        for (unsigned i=0;i<4;i++) out[252+i]=(uint8_t)(sum>>(8*i));
    }
}

static void expect_select(const uint8_t *a, const uint8_t *b,
                          enum nd_state_result want, struct nd_state *out) {
    enum nd_state_result got = nd_state_select(a, ND_STATE_BYTES, b, ND_STATE_BYTES, out);
    if (got != want) {
        fprintf(stderr, "select: got %d want %d\n", (int)got, (int)want);
        assert(0);
    }
}

/* Independent Python struct.pack fixture, with the reserved range zeroed. */
static const uint8_t golden[ND_STATE_BYTES] = {
    [0]=84, [1]=83, [2]=68, [3]=78, [4]=1, [8]=7, [20]=2, [24]=2, [28]=7, [32]=217, [36]=218, [40]=219, [44]=220, [48]=221, [52]=222, [56]=223, [60]=224, [252]=95, [253]=57, [254]=122, [255]=244
};

/* Interrupt every prefix of every write to the inactive copy. */
static void transition(struct nd_state *s,enum nd_action op) {
    struct nd_state next,got;
    uint8_t old[256],newer[256],partial[256];
    assert(nd_state_step(s,op,s->generation,true,true,&next));
    assert(next.generation==s->generation+1);
    assert(nd_state_write(s,old,256) && nd_state_write(&next,newer,256));
    for (size_t n=0;n<=256;n++) {
        memset(partial,0xa5,sizeof partial);
        memcpy(partial,newer,n);
        enum nd_state_result r=nd_state_select(old,256,partial,256,&got);
        assert(r==ND_STATE_OK || r==ND_STATE_UPDATE_PENDING);
        assert((r==ND_STATE_UPDATE_PENDING)==(got.flags==1));
        assert(got.generation==(n==256 ? next.generation:s->generation));
        assert(got.preferred==(n==256 ? next.preferred:s->preferred));
    }
    *s=next;
}

static void transactions(void) {
    struct nd_state s,d;
    fill(&s,4,0,0,0);
    assert(!nd_state_step(&s,ND_CONFIRM,4,true,true,&d));
    assert(!nd_state_step(&s,ND_PREPARE,3,true,true,&d));
    transition(&s,ND_PREPARE);
    assert(!nd_state_step(&s,ND_STAGE,5,false,true,&d));
    transition(&s,ND_CANCEL);
    transition(&s,ND_PREPARE);
    transition(&s,ND_STAGE);
    assert(!nd_state_step(&s,ND_CONFIRM,s.generation,true,true,&d));
    transition(&s,ND_SPEND);
    assert(!nd_state_step(&s,ND_CONFIRM,s.generation,true,false,&d));
    assert(!nd_state_step(&s,ND_CONFIRM,s.generation,false,true,&d));
    transition(&s,ND_CONFIRM);
    assert(s.preferred==1 && !s.trial && !s.tries);
    transition(&s,ND_PREPARE);
    transition(&s,ND_STAGE);
    transition(&s,ND_SPEND);
    transition(&s,ND_SPEND);
    assert(!nd_state_step(&s,ND_SPEND,s.generation,true,false,&d));
    transition(&s,ND_CANCEL);
    assert(s.preferred==1);
    s.generation=UINT32_MAX;
    assert(!nd_state_step(&s,ND_PREPARE,UINT32_MAX,true,false,&d));
    assert(nd_restart(1) && nd_restart(2) && !nd_restart(3));
}

int main(void) {
    transactions();
    /* Roundtrip and checksum rejection. */
    struct nd_state base, decoded;
    uint8_t raw[ND_STATE_BYTES], other[ND_STATE_BYTES];
    fill(&base, 7, 0, 2, 2);
    memset(base.reserved,0xaa,sizeof base.reserved);
    ser(&base, raw);
    assert(!memcmp(raw,golden,256));
    assert(!nd_state_write(&base,other,255));
    assert(nd_state_select(raw,SIZE_MAX,NULL,0,&decoded)==ND_STATE_CORRUPT);
    memcpy(other,raw,256);
    other[64]=1;
    uint32_t h=2166136261u;
    for (unsigned i=0;i<252;i++) h=(h^other[i])*16777619u;
    for (unsigned i=0;i<4;i++) other[252+i]=(uint8_t)(h>>(8*i));
    assert(!nd_state_decode(other,256,&decoded));
    assert(nd_state_decode(raw, ND_STATE_BYTES, &decoded));
    assert(decoded.generation == 7 && decoded.preferred == 0 &&
           decoded.trial == 2 && decoded.tries == 2);
    for (size_t i = 0; i < ND_STATE_BYTES; ++i) {
        uint8_t bad[ND_STATE_BYTES];
        memcpy(bad, raw, sizeof bad);
        bad[i] ^= 0x5au;
        assert(!nd_state_decode(bad, ND_STATE_BYTES, &decoded));
    }
    assert(!nd_state_decode(raw, ND_STATE_BYTES - 1, &decoded));
    assert(!nd_state_decode(NULL, ND_STATE_BYTES, &decoded));
    assert(!nd_state_decode(raw, ND_STATE_BYTES, NULL));

    /* Field bounds: only documented values decode. */
    struct nd_state bad = base;
    bad.preferred = 2; ser(&bad, raw); assert(!nd_state_decode(raw, ND_STATE_BYTES, &decoded));
    bad = base; bad.trial = 3; ser(&bad, raw); assert(!nd_state_decode(raw, ND_STATE_BYTES, &decoded));
    bad = base; bad.tries = 3; ser(&bad, raw); assert(!nd_state_decode(raw, ND_STATE_BYTES, &decoded));
    bad = base; bad.tries = 1; bad.trial = 0; ser(&bad, raw);
    assert(!nd_state_decode(raw, ND_STATE_BYTES, &decoded));
    bad = base; bad.preferred = 0; bad.trial = 1; ser(&bad, raw);
    assert(!nd_state_decode(raw, ND_STATE_BYTES, &decoded));
    bad = base; bad.flags = 2; ser(&bad, raw); assert(!nd_state_decode(raw, ND_STATE_BYTES, &decoded));

    /* Update in progress is a committed intent and is never treated as safe. */
    struct nd_state pending = base;
    pending.flags = 1;
    ser(&pending, raw);
    assert(nd_state_decode(raw, ND_STATE_BYTES, &decoded));
    expect_select(raw, NULL, ND_STATE_UPDATE_PENDING, &decoded);

    /* Two-slot selection: generation wins, equal generation agrees, conflict corrupts. */
    struct nd_state older, newer;
    fill(&older, 5, 0, 0, 0); ser(&older, raw);
    fill(&newer, 6, 1, 0, 0); ser(&newer, other);
    expect_select(raw, other, ND_STATE_OK, &decoded);
    assert(decoded.generation == 6 && decoded.preferred == 1);
    expect_select(other, raw, ND_STATE_OK, &decoded);
    assert(decoded.generation == 6);

    struct nd_state downgrade=newer;
    downgrade.rollback_floor=4;
    ser(&downgrade,other);
    expect_select(raw,other,ND_STATE_CORRUPT,&decoded);
    struct nd_state same = older;
    uint8_t sameb[ND_STATE_BYTES];
    ser(&same, sameb);
    expect_select(raw, sameb, ND_STATE_OK, &decoded);

    struct nd_state conflict = older;
    conflict.image_digest[0] ^= 1u; ser(&conflict, sameb);
    expect_select(raw, sameb, ND_STATE_CORRUPT, &decoded);

    /* Torn write: the newer generation's second slot is garbage. */
    uint8_t garbage[ND_STATE_BYTES];
    memset(garbage, 0xa5, sizeof garbage);
    expect_select(raw, garbage, ND_STATE_OK, &decoded);
    assert(decoded.generation == 5);

    /* Both slots corrupt: fail closed with corrupted classification. */
    uint8_t garbage2[ND_STATE_BYTES];
    memset(garbage2, 0x11, sizeof garbage2);
    expect_select(garbage, garbage2, ND_STATE_CORRUPT, &decoded);
    expect_select(NULL, NULL, ND_STATE_EMPTY, &decoded);
    uint8_t zero[ND_STATE_BYTES];
    memset(zero, 0, sizeof zero);
    expect_select(zero, zero, ND_STATE_EMPTY, &decoded);

    /* Interrupted transition: an older accepted record and a pending newer
       record select the newer but flag it, so boot must fall back. */
    struct nd_state pend2;
    fill(&pend2, 9, 0, 2, 1);
    pend2.flags = 1;
    uint8_t pbytes[ND_STATE_BYTES];
    ser(&pend2, pbytes);
    expect_select(raw, pbytes, ND_STATE_UPDATE_PENDING, &decoded);
    assert(decoded.generation == 9);

    printf("recovery state integrity, selection and interruption simulation passed\n");
    return 0;
}
