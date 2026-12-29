#include "state.h"

static void put32(uint8_t *p, uint32_t x) {
    for (unsigned i=0;i<4;i++) p[i]=(uint8_t)(x>>(8*i));
}
static uint32_t get32(const uint8_t *p) {
    uint32_t x=0;
    for (unsigned i=0;i<4;i++) x|=(uint32_t)p[i]<<(8*i);
    return x;
}
static bool equal_bytes(const uint8_t *a,const uint8_t *b,size_t n) {
    for (size_t i=0;i<n;i++) if (a[i]!=b[i]) return false;
    return true;
}
static void assign(struct nd_state *dst,const struct nd_state *src) {
    /* Keep this freestanding even on compilers lowering large copies to memcpy. */
    volatile uint8_t *p=(volatile uint8_t *)dst;
    for (size_t i=0;i<sizeof *dst;i++) p[i]=((const uint8_t *)src)[i];
}
static uint32_t checksum(const uint8_t *p) {
    uint32_t h=2166136261u;
    for (unsigned i=0;i<252;i++) h=(h^p[i])*16777619u;
    return h;
}

bool nd_state_valid(const struct nd_state *s) {
    return s && s->flags<=1 && s->preferred<=1 && s->trial<=2 &&
        s->tries<=2 && (s->trial || !s->tries) && s->trial!=s->preferred+1;
}

static void pack(const struct nd_state *s,uint8_t *out) {
    put32(out,ND_STATE_MAGIC);
    put32(out+4,ND_STATE_VERSION);
    put32(out+8, s->generation);
    put32(out+12,s->flags);
    put32(out+16,s->preferred);
    put32(out+20,s->trial);
    put32(out+24,s->tries);
    put32(out+28,s->rollback_floor);
    for (unsigned i=0;i<8;i++) put32(out+32+4*i,s->image_digest[i]);
    for (unsigned i=64;i<252;i++) out[i]=0;
    put32(out+252,checksum(out));
}

bool nd_state_write(const struct nd_state *s,uint8_t *out,size_t len) {
    if (!nd_state_valid(s) || !out || len!=ND_STATE_BYTES) return false;
    pack(s,out);
    return true;
}

/* Compatibility helper for old callers. Persist only nd_state_write output. */
void nd_state_encode(struct nd_state *s) {
    if (!s) return;
    uint8_t buf[ND_STATE_BYTES];
    pack(s,buf);
    s->magic=ND_STATE_MAGIC;
    s->version=ND_STATE_VERSION;
    for (unsigned i=0;i<sizeof s->reserved;i++) s->reserved[i]=0;
    s->checksum=get32(buf+252);
}

bool nd_state_decode(const void *bytes,size_t len,struct nd_state *out) {
    const uint8_t *p=bytes;
    if (!p || !out || len!=ND_STATE_BYTES || get32(p)!=ND_STATE_MAGIC ||
        get32(p+4)!=ND_STATE_VERSION || checksum(p)!=get32(p+252)) return false;
    for (unsigned i=64;i<252;i++) if (p[i]) return false;
    struct nd_state s;
    s.generation=get32(p+8);
    s.flags=get32(p+12);
    s.preferred=get32(p+16);
    s.trial=get32(p+20);
    s.tries=get32(p+24);
    s.rollback_floor=get32(p+28);
    for (unsigned i=0;i<8;i++) s.image_digest[i]=get32(p+32+4*i);
    if (!nd_state_valid(&s)) return false;
    nd_state_encode(&s);
    assign(out,&s);
    return true;
}

static bool empty(const uint8_t *p,size_t n) {
    if (!n || !p) return true;
    if (n!=ND_STATE_BYTES) return false;
    for (unsigned i=0;i<ND_STATE_BYTES;i++) if (p[i]) return false;
    return true;
}

enum nd_state_result nd_state_select(const void *slot_a,size_t na,const void *slot_b,
                                     size_t nb,struct nd_state *out) {
    struct nd_state a,b;
    bool va=nd_state_decode(slot_a,na,&a), vb=nd_state_decode(slot_b,nb,&b);
    if (!va && !vb)
        return empty(slot_a,na) && empty(slot_b,nb) ? ND_STATE_EMPTY : ND_STATE_CORRUPT;
    if (va && vb && a.generation==b.generation && !equal_bytes(slot_a,slot_b,ND_STATE_BYTES))
        return ND_STATE_CORRUPT;
    const struct nd_state *best=va && (!vb || a.generation>=b.generation) ? &a : &b;
    if (va && vb && (best->rollback_floor<a.rollback_floor || best->rollback_floor<b.rollback_floor))
        return ND_STATE_CORRUPT;
    if (out) assign(out,best);
    return best->flags ? ND_STATE_UPDATE_PENDING : ND_STATE_OK;
}

/* Platform authenticates current metadata, candidate set and acknowledgement.
 * Never mutate the caller's known-good state or storage on failure. */
bool nd_state_step(const struct nd_state *s,enum nd_action action,uint32_t expected,
                   bool verified,bool confirmed,struct nd_state *out) {
    if (!out || !nd_state_valid(s) || s->generation!=expected ||
        s->generation == UINT32_MAX) return false;
    struct nd_state next;
    assign(&next,s);
    switch (action) {
    case ND_PREPARE:
        if (s->flags || s->trial) return false;
        next.flags=1;
        break;
    case ND_STAGE:
        if (!s->flags || s->trial || !verified) return false;
        next.flags=0;
        next.trial=2-s->preferred;
        next.tries=2;
        break;
    case ND_SPEND:
        if (s->flags || !s->trial || !s->tries || !verified) return false;
        next.tries--;
        break;
    case ND_CONFIRM:
        if (s->flags || !s->trial || s->tries==2 || !verified || !confirmed) return false;
        next.preferred=s->trial-1;
        next.trial=next.tries=0;
        break;
    case ND_CANCEL:
        if (!s->flags && !s->trial) return false;
        next.flags=next.trial=next.tries=0;
        break;
    default: return false;
    }
    next.generation++;
    nd_state_encode(&next);
    assign(out,&next);
    return true;
}
