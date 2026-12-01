/* Synthetic replay only. No clocks, sockets, DSI library or target access. */
#include "rpm_policy.h"
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv)
{
    struct mr_profile p={7,0x06f0,0x0050,0x1234,12,0xf0,0x63,0};
    struct mr_profile other=p;
    struct mr_trial t;
    const unsigned char good[]={0xf0,0x63,0x71,0x01,0x0f,0x0b,0x12,0,4,0x41,0x0c,0x0a,0x70};
    const unsigned char pending[]={0xf0,0x63,0x7f,0x31,0x78};
    const unsigned char refused[]={0xf0,0x63,0x7f,0x31,0x11};
    const char *name;
    unsigned action;
    uint64_t close_at=700;
    int complete;
    if (argc==1 || (argc==2 && !strcmp(argv[1],"--help"))) {
        puts("Usage: host_replay --replay success|pending|timeout|no-server|bad-clock|stop-stuck|cleanup-failed|wrong-session|refused|late-send");
        puts("HOST-ONLY synthetic lifecycle model; no DSI/QNX/vehicle operation.");
        return 0;
    }
    if (argc!=3 || strcmp(argv[1],"--replay")) return 2;
    name=argv[2];
    if (strcmp(name,"success") && strcmp(name,"pending") && strcmp(name,"timeout") &&
        strcmp(name,"no-server") && strcmp(name,"bad-clock") && strcmp(name,"stop-stuck") &&
        strcmp(name,"cleanup-failed") && strcmp(name,"wrong-session") &&
        strcmp(name,"refused") && strcmp(name,"late-send")) return 2;
    action=mr_start(&t,&p,100,1);
    if (action!=MR_START_DSI) return 3;
    if (!strcmp(name,"no-server")) {
        mr_step(&t,2100,1,MR_TICK,0,0,0); close_at=2200;
    } else {
        mr_step(&t,200,1,MR_SERVER_UP,0,0,0);
        mr_step(&t,300,1,MR_CLIENT_UP,0,0,0);
        mr_step(&t,400,1,MR_TARGET_UP,0,0,0);
        mr_step(&t,!strcmp(name,"late-send") ? 2400 : 500,1,MR_SEND_OK,0,0,0);
        if (!strcmp(name,"late-send")) close_at=2500;
        else if (!strcmp(name,"bad-clock")) mr_step(&t,499,1,MR_TICK,0,0,0);
        else if (!strcmp(name,"pending")) {
            mr_step(&t,1400,1,MR_PACKET,&p,pending,sizeof(pending));
            mr_step(&t,3000,1,MR_PACKET,&p,pending,sizeof(pending));
            mr_step(&t,4000,1,MR_PACKET,&p,good,sizeof(good)); close_at=4100;
        } else if (!strcmp(name,"timeout") || !strcmp(name,"wrong-session")) {
            if (!strcmp(name,"wrong-session")) {
                other.session=8; mr_step(&t,1200,1,MR_PACKET,&other,good,sizeof(good));
            }
            mr_step(&t,2500,1,MR_TICK,0,0,0); close_at=2600;
        } else if (!strcmp(name,"refused")) mr_step(&t,600,1,MR_PACKET,&p,refused,sizeof(refused));
        else mr_step(&t,600,1,MR_PACKET,&p,good,sizeof(good));
        if (!strcmp(name,"stop-stuck")) mr_step(&t,2600,1,MR_TICK,0,0,0);
    }
    if (t.phase==MR_STOPPING) {
        mr_step(&t,close_at,1,MR_STOP_OK,0,0,0);
        mr_step(&t,close_at+100,1,!strcmp(name,"cleanup-failed") ? MR_CLEANUP_FAILED : MR_CLEANUP_OK,0,0,0);
    }
    complete=mr_model_complete(&t);
    printf("{\"kind\":\"synthetic_most_rpm_model\",\"scenario\":\"%s\","
           "\"phase\":%d,\"reason\":%d,\"send_confirmations\":%u,"
           "\"model_complete\":%s,\"rpm\":",name,t.phase,t.reason,t.sends,complete?"true":"false");
    if (complete) printf("%.2f",t.rpm_quarters/4.0); else fputs("null",stdout);
    puts(",\"native_execution\":false,\"live_RPM_verified\":false,"
         "\"route_and_session_fixture_only\":true,\"scheduling_simulated\":true,"
         "\"producer_freshness_verified\":false}");
    return 0;
}
