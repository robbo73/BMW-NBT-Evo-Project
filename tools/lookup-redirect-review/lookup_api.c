/* Compile/preprocess only. No main(), namespace attachment or executable.
 * These functions type-check SDK expressions; nothing invokes them.
 * Their presence does not establish the client-side redirect protocol.
 */
#include <stddef.h>
#include <fcntl.h>
#include <sys/iofunc.h>
#include <sys/dispatch.h>
#include <sys/resmgr.h>
#include <sys/iomsg.h>

#define NBT_CHECK(name, expression) typedef char name[(expression) ? 1 : -1]
NBT_CHECK(nbt_arm_pointer_4, sizeof(void *) == 4);
NBT_CHECK(nbt_link_reply_20, sizeof(struct _io_connect_link_reply) == 20);
NBT_CHECK(nbt_link_reserved_0, offsetof(struct _io_connect_link_reply, reserved1) == 0);
NBT_CHECK(nbt_link_file_type_4, offsetof(struct _io_connect_link_reply, file_type) == 4);
NBT_CHECK(nbt_link_eflag_8, offsetof(struct _io_connect_link_reply, eflag) == 8);
NBT_CHECK(nbt_link_reserved2_9, offsetof(struct _io_connect_link_reply, reserved2) == 9);
NBT_CHECK(nbt_link_chroot_10, offsetof(struct _io_connect_link_reply, chroot_len) == 10);
NBT_CHECK(nbt_link_umask_12, offsetof(struct _io_connect_link_reply, umask) == 12);
NBT_CHECK(nbt_link_entries_16, offsetof(struct _io_connect_link_reply, nentries) == 16);
NBT_CHECK(nbt_link_path_18, offsetof(struct _io_connect_link_reply, path_len) == 18);
NBT_CHECK(nbt_ret_flag, (unsigned)_IO_CONNECT_RET_FLAG == 0x80000000U);
NBT_CHECK(nbt_ret_link, (unsigned)_IO_CONNECT_RET_LINK == 0x00010000U);

/* Inspect these constants in the emitted assembly; no target execution. */
const unsigned int nbt_lookup_values[] = {
    sizeof(void *), sizeof(struct _io_connect_link_reply),
    sizeof(struct _io_connect), offsetof(struct _io_connect, path),
    offsetof(struct _io_connect, subtype), offsetof(struct _io_connect, ioflag),
    offsetof(struct _io_connect, path_len), offsetof(struct _io_connect, eflag),
    offsetof(resmgr_context_t, status), offsetof(resmgr_context_t, iov),
    _IO_CONNECT_RET_FLAG, _IO_CONNECT_RET_LINK, _IO_CONNECT_RET_MSG,
    _IO_CONNECT_COMBINE, _IO_CONNECT_COMBINE_CLOSE, _IO_CONNECT_OPEN,
    _IO_CONNECT_READLINK, _IO_CONNECT_EFLAG_DIR, _IO_CONNECT_EFLAG_DOT,
    _IO_CONNECT_EFLAG_DOTDOT, _IO_FLAG_RD, _IO_FLAG_WR,
    O_CREAT, O_TRUNC, O_EXCL, _RESMGR_NPARTS(1), _RESMGR_NPARTS(2)
};

/* This checks the open-handler type, without installing a handler anywhere. */
void nbt_lookup_assign_open(resmgr_connect_funcs_t *functions,
    int (*candidate)(resmgr_context_t *, io_open_t *, iofunc_attr_t *, void *))
{
    functions->open = candidate;
}

/* The macro adds the high return flag as well as the LINK bit. */
int nbt_lookup_status_expression(resmgr_context_t *context)
{
    _IO_SET_CONNECT_RET(context, _IO_CONNECT_RET_LINK);
    return context->status;
}

/* Capture how the SDK turns one stable buffer into a resource-manager reply.
 * There is no reply payload builder here, and no reply is sent.
 */
int nbt_lookup_reply_expression(resmgr_context_t *context,
                                const void *buffer, unsigned length)
{
    return _RESMGR_PTR(context, buffer, length);
}
