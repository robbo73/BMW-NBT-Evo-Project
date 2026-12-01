/* Host callback fixtures only. Not QNX headers, an IPC emulator or an ABI model. */
#ifndef NBT_LOOKUP_QNX_STUB_H
#define NBT_LOOKUP_QNX_STUB_H
#include <stddef.h>
#include <stdint.h>
#include <sys/stat.h>
#include <sys/uio.h>
#include <time.h>
struct _io_connect {
    uint16_t type, subtype;
    uint32_t file_type;
    uint16_t reply_max, entry_max;
    uint32_t key, handle, ioflag, mode;
    uint16_t sflag, access, zero, path_len;
    uint8_t eflag, extra_type;
    uint16_t extra_len;
    char path[1];
};
struct _io_connect_link_reply {
    uint32_t reserved1, file_type;
    uint8_t eflag, reserved2[1];
    uint16_t chroot_len;
    uint32_t umask;
    uint16_t nentries, path_len;
};
typedef union { struct _io_connect connect; } io_open_t;
typedef struct { int unused; } dispatch_t;
typedef struct {
    int rcvid;
    struct { int msglen, srcmsglen; } info;
    void *msg;
    int offset, status;
    unsigned msg_max_size;
    struct iovec iov[1];
} resmgr_context_t;
typedef union { resmgr_context_t resmgr_context; } dispatch_context_t;
typedef struct { mode_t mode; } iofunc_attr_t;
typedef struct {
    unsigned nfuncs;
    int (*open)(resmgr_context_t *, io_open_t *, iofunc_attr_t *, void *);
    void *other[7];
} resmgr_connect_funcs_t;
typedef struct { unsigned nfuncs; void *other[26]; } resmgr_io_funcs_t;
typedef struct { unsigned nparts_max, msg_max_size; } resmgr_attr_t;
#define _IO_CONNECT 0x100
#define _IO_CONNECT_COMBINE 0
#define _IO_CONNECT_COMBINE_CLOSE 1
#define _IO_CONNECT_OPEN 2
#define _IO_FLAG_RD 1
#define _IO_FLAG_WR 2
#define _IO_CONNECT_RET_FLAG 0x80000000U
#define _IO_CONNECT_RET_LINK 0x10000U
#define _IO_SET_CONNECT_RET(c,s) ((c)->status = (int)(_IO_CONNECT_RET_FLAG | (s)))
#define _RESMGR_NPARTS(n) (-(n))
#define _RESMGR_CONNECT_NFUNCS 8
#define _RESMGR_IO_NFUNCS 26
#define _FTYPE_ANY 0
#define _RESMGR_DETACH_ALL 0
/* SETIOV is intentionally absent. */
dispatch_t *dispatch_create(void);
int dispatch_destroy(dispatch_t *);
dispatch_context_t *dispatch_context_alloc(dispatch_t *);
void dispatch_context_free(dispatch_context_t *);
dispatch_context_t *dispatch_block(dispatch_context_t *);
int dispatch_handler(dispatch_context_t *);
int dispatch_timeout(dispatch_t *, struct timespec *);
void iofunc_attr_init(iofunc_attr_t *, mode_t, iofunc_attr_t *, void *);
int resmgr_attach(dispatch_t *, resmgr_attr_t *, const char *, int, unsigned,
    const resmgr_connect_funcs_t *, const resmgr_io_funcs_t *, iofunc_attr_t *);
int resmgr_detach(dispatch_t *, int, unsigned);
#endif
