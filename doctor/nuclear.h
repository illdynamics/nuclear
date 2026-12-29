#ifndef NUCLEAR_RECOVERY_H
#define NUCLEAR_RECOVERY_H
#include "doctor.h"

/* Firmware boundary. Supply authenticated state and debounced physical input.
 * A consumer must atomically validate and spend a fresh request/budget. */
typedef bool (*nc_consume)(void *, enum nd_request);
struct nc_event {
    bool menu, shortcut, one_shot, normal_retries_exhausted;
    unsigned failed_normal_starts;
};
enum nd_route nc_recovery(const struct nd_boot *, struct nc_event,
                          nc_consume, nd_reserve, void *);
#endif
