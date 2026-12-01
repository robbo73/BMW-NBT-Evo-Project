/* Exercise actual callback and SDK wrapper against host-only fixture types. */
#define main nbt_trial_main_not_run
#include "../metadata_trial.c"
#undef main

dispatch_t *dispatch_create(void) { return NULL; }
int dispatch_destroy(dispatch_t *p) { (void)p; return 0; }
dispatch_context_t *dispatch_context_alloc(dispatch_t *p) { (void)p; return NULL; }
void dispatch_context_free(dispatch_context_t *p) { (void)p; }
dispatch_context_t *dispatch_block(dispatch_context_t *p) { (void)p; return NULL; }
int dispatch_handler(dispatch_context_t *p) { (void)p; return -1; }
int dispatch_timeout(dispatch_t *p, struct timespec *t) { (void)p; (void)t; return -1; }
void iofunc_attr_init(iofunc_attr_t *a, mode_t m, iofunc_attr_t *b, void *c)
{ (void)b; (void)c; a->mode = m; }
int resmgr_attach(dispatch_t *a, resmgr_attr_t *b, const char *c, int d, unsigned e,
    const resmgr_connect_funcs_t *f, const resmgr_io_funcs_t *g, iofunc_attr_t *h)
{ (void)a; (void)b; (void)c; (void)d; (void)e; (void)f; (void)g; (void)h; return -1; }
int resmgr_detach(dispatch_t *a, int b, unsigned c)
{ (void)a; (void)b; (void)c; return 0; }

int probe_callback(const char *backing, const unsigned char *request,
                     unsigned length, int variant, unsigned char *packet,
                     unsigned char *snapshot, long long *values)
{
    union { io_open_t message; unsigned char bytes[2057]; } frame;
    io_open_t *msg = &frame.message;
    resmgr_context_t c;
    struct stat info;
    int rc;
    if (length > sizeof(frame) || !request) return -999;
    memset(&frame, 0, sizeof(frame)); memset(&c, 0, sizeof(c));
    memcpy(frame.bytes, request, length);
    memset(&provider_identity, 0, sizeof(provider_identity));
    memset(&stat_snapshot, 0, sizeof(stat_snapshot));
    if (lstat(backing, &info)) return -999;
    provider_identity.file_dev = (uint64_t)info.st_dev;
    provider_identity.file_ino = (uint64_t)info.st_ino;
    if (snprintf(provider_paths.backing, sizeof(provider_paths.backing), "%s", backing) < 0)
        return -999;
    if (nbt_metadata_reply(123, reply, sizeof(reply), &reply_length)) return -999;
    accepted = refused = opened = statted = 0;
    c.msg = msg; c.msg_max_size = 2048;
    c.info.msglen = (int)length; c.info.srcmsglen = 0;
    c.status = 17;
    switch (variant) {
    case 1: c.info.srcmsglen = 1; break;
    case 2: c.info.srcmsglen = -1; break;
    case 3: c.info.srcmsglen = 2147483647; break;
    case 4: c.msg = NULL; break;
    case 5: c.offset = 1; break;
    case 6: c.info.msglen = -1; break;
    case 7: c.msg_max_size = 56; break;
    case 8: c.msg_max_size = 4096; break;
    case 9: c.msg_max_size = 40; break;
    case 10: accepted = opened = 32; break;
    case 11: provider_identity.file_ino++; break;
    case 13: c.msg_max_size = 2056; break;
    case 14: c.msg_max_size = 2057; break;
    }
    rc = redirect_open(variant == 12 ? NULL : &c, msg, NULL, NULL);
    values[0] = accepted; values[1] = refused;
    values[2] = (uint32_t)c.status; values[3] = c.iov[0].iov_len;
    values[4] = c.iov[0].iov_base == reply;
    values[5] = opened; values[6] = statted; values[7] = stat_snapshot.seen;
    values[8] = stat_snapshot.policy; values[9] = stat_snapshot.msglen;
    values[10] = stat_snapshot.capacity; values[11] = stat_snapshot.captured;
    values[12] = stat_snapshot.clipped; values[13] = last_policy;
    values[14] = last_subtype; values[15] = last_msglen;
    memcpy(packet, reply, reply_length);
    memcpy(snapshot, stat_snapshot.bytes, STAT_SNAPSHOT_CAP);
    return rc;
}
