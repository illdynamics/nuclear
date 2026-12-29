#ifndef NC_VERIFIED_H
#define NC_VERIFIED_H
#include "nuclear.h"
/* The trusted platform adapter must bind the image, board, slot, version
 * and boot epoch to authenticated metadata and a monotonic rollback floor.
 * Input events come only from the authorized selector. */
struct nc_platform {
    bool (*load_authenticated)(void *, struct nd_boot *);
    bool (*image_allowed)(void *, unsigned);
    bool (*arm_watchdog)(void *, unsigned);
    nc_consume consume;
    nd_reserve reserve;
    bool (*return_verified_menu)(void *);
};
enum nd_route nc_verified(const struct nc_platform *, void *, bool, struct nc_event);
bool nc_exit(const struct nc_platform *, void *);
#endif
