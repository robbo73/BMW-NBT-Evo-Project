/* SDK layout/constants and a typed read-only request example. Assembly only. */
#include "stat_policy.h"
#include <fcntl.h>
#include <sys/iofunc.h>
#include <sys/dispatch.h>
#include <sys/resmgr.h>
#include <sys/iomsg.h>
#include <sys/neutrino.h>

#define CHECK(name, expression) typedef char name[(expression) ? 1 : -1]
CHECK(stat_type, _IO_STAT == 0x104);
CHECK(stat_size, sizeof(struct _io_stat) == 8);
CHECK(stat_type_offset, offsetof(struct _io_stat, type) == 0);
CHECK(stat_length_offset, offsetof(struct _io_stat, combine_len) == 2);
CHECK(stat_zero_offset, offsetof(struct _io_stat, zero) == 4);
CHECK(combine_close_subtype, _IO_CONNECT_COMBINE_CLOSE == 1);
CHECK(open_subtype, _IO_CONNECT_OPEN == 2);
CHECK(connect_path_offset, offsetof(struct _io_connect, path) == 40);
CHECK(connect_extra_length_offset, offsetof(struct _io_connect, extra_len) == 38);
CHECK(message_alignment, _QNX_MSG_ALIGN == 8);
CHECK(combine_flag, _IO_COMBINE_FLAG == 0x8000);
CHECK(noctty_flag, O_NOCTTY == 0x800);
CHECK(nonblock_flag, O_NONBLOCK == 0x80);
CHECK(stat_open_flags, (O_NOCTTY | O_NONBLOCK) == 0x880);

const unsigned nbt_stat_sdk_constants[] = {
    _IO_STAT, sizeof(struct _io_stat),
    offsetof(struct _io_stat, type), offsetof(struct _io_stat, combine_len),
    offsetof(struct _io_stat, zero), _IO_CONNECT_COMBINE_CLOSE,
    _IO_CONNECT_OPEN, offsetof(struct _io_connect, path),
    offsetof(struct _io_connect, extra_len), _QNX_MSG_ALIGN,
    _IO_COMBINE_FLAG, O_NOCTTY, O_NONBLOCK, O_NOCTTY | O_NONBLOCK
};
const struct _io_stat nbt_stat_sdk_example = { _IO_STAT, sizeof(struct _io_stat), 0 };
