#ifndef ND_SUPERVISOR_H
#define ND_SUPERVISOR_H
#include <stdbool.h>
static inline bool nd_restart(unsigned failures) { return failures < 3u; }
#endif
