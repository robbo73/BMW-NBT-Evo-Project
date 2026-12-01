/* Host-only fixed RPM protocol/model. See LICENSE and PROVENANCE.json. */
#ifndef NBT_MOST_RPM_POLICY_H
#define NBT_MOST_RPM_POLICY_H
#if defined(__QNX__) || defined(__QNXNTO__)
#error "Host-only model: no QNX build or vehicle adapter is implemented"
#endif
#include <stddef.h>
#include <stdint.h>

enum { MR_REQUEST_BYTES=11, MR_MAX_REPLY=13, MR_TOTAL_MS=12000,
       MR_PHASE_MS=2000, MR_REQUEST_HARD_MS=5000, MR_CLEANUP_MS=1000 };
enum mr_packet { MR_IGNORE=0, MR_VALUE=1, MR_PENDING=2, MR_ROUTE_REFUSED=3,
                 MR_ECU_REFUSED=4, MR_MALFORMED=5 };
/* This is supplied fixture metadata, NOT a recovered DSI event declaration.
 * A future adapter must validate extraction and expected route/session values. */
struct mr_profile {
    uint32_t session;
    uint16_t key, function, device;
    uint8_t operation, source, destination, reserved;
};
struct mr_value { uint16_t rpm_quarters; uint8_t nrc, reserved; };
int mr_profile_valid(const struct mr_profile *profile);
int mr_build_request(unsigned char *out, size_t capacity, size_t *length);
int mr_classify(const struct mr_profile *expected, const struct mr_profile *observed,
                const unsigned char *packet, size_t length, struct mr_value *out);

enum mr_phase { MR_CLOSED=0, MR_WAIT_SERVER=1, MR_WAIT_CLIENT=2,
    MR_WAIT_TARGET=3, MR_WAIT_SEND=4, MR_WAIT_REPLY=5, MR_STOPPING=6,
    MR_CLEANING=7, MR_ABANDONED=8 };
enum mr_reason { MR_RUNNING=0, MR_SUCCESS=1, MR_BAD_PROFILE=2,
    MR_BAD_CLOCK=3, MR_TOTAL_TIMEOUT=4, MR_PHASE_TIMEOUT=5,
    MR_REPLY_TIMEOUT=6, MR_SEND_ERROR=7, MR_PROTOCOL_ERROR=8,
    MR_ROUTE_ERROR=9, MR_ECU_ERROR=10, MR_DISCONNECTED=11,
    MR_CANCELLED=12, MR_ORDER_ERROR=13, MR_STOP_ERROR=14,
    MR_CLEANUP_ERROR=15 };
enum mr_event { MR_TICK=0, MR_SERVER_UP=1, MR_CLIENT_UP=2, MR_TARGET_UP=3,
    MR_SEND_OK=4, MR_SEND_FAILED=5, MR_PACKET=6, MR_DISCONNECT=7,
    MR_STOP_OK=8, MR_STOP_FAILED=9, MR_CLEANUP_OK=10,
    MR_CLEANUP_FAILED=11, MR_CANCEL=12 };
enum mr_action { MR_NONE=0, MR_START_DSI=1, MR_REQUEST_CLIENT=2,
    MR_REGISTER_TARGET=4, MR_SEND_RPM=8, MR_STOP_DSI=16,
    MR_LOCAL_CLEANUP=32, MR_CONTAIN_PROCESS=64 };
struct mr_trial {
    uint64_t started, last, phase_started, sent, quiet_since;
    struct mr_profile profile;
    int phase, reason;
    unsigned sends, candidate, stop_done, cleanup_done;
    uint16_t rpm_quarters;
};
unsigned mr_start(struct mr_trial *trial, const struct mr_profile *profile,
                  uint64_t now, int clock_ok);
unsigned mr_step(struct mr_trial *trial, uint64_t now, int clock_ok, int event,
                 const struct mr_profile *observed,
                 const unsigned char *packet, size_t length);
int mr_model_complete(const struct mr_trial *trial);
#endif
