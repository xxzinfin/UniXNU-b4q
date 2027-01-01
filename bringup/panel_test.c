#include "panel.h"
#define CHECK(e) do {if(!(e))return __LINE__;}while(0)
int panel_tests(void) {
    Panel p={0};
    Pixel v;
    CHECK(!b4q_contact(&p,0,0,0,CONTACT_BEGIN,0,0,&v));
    CHECK(!b4q_switch(&p,0,1) && p.screen==B4Q_INNER);
    unsigned g=p.generation;
    for(unsigned i=0;i<10;i++){
        CHECK(b4q_contact(&p,g,1,i,CONTACT_BEGIN,0,0,&v) && !v.x && !v.y);
        CHECK(!b4q_contact(&p,g,1,i,CONTACT_BEGIN,1,1,&v));
    }
    CHECK(!b4q_switch(&p,0,1) && p.generation==g && p.active==1023);
    CHECK(!b4q_contact(&p,g,1,10,CONTACT_BEGIN,0,0,&v));
    for(unsigned i=0;i<=4094;i++){
        CHECK(b4q_contact(&p,g,1,0,CONTACT_MOVE,i,i,&v));
        CHECK(v.x<=1079 && v.y<=2639);
    }
    CHECK(v.x==1079 && v.y==2639);
    CHECK(!b4q_contact(&p,g,1,9,CONTACT_MOVE,4095,0,&v));
    CHECK(b4q_switch(&p,1,1)==1023 && p.screen==B4Q_COVER);
    CHECK(!b4q_contact(&p,g,2,0,CONTACT_BEGIN,0,0,&v));
    g=p.generation;
    CHECK(b4q_contact(&p,g,2,0,CONTACT_BEGIN,511,259,&v) && v.x==259 && v.y==0);
    CHECK(!b4q_contact(&p,g,2,2,CONTACT_BEGIN,0,0,&v));
    CHECK(b4q_contact(&p,g,2,1,CONTACT_BEGIN,0,0,&v) && !v.x && v.y==511);
    CHECK(b4q_contact(&p,g,2,0,CONTACT_END,0,0,0));
    CHECK(b4q_switch(&p,1,0)==2 && p.screen==B4Q_OFF);
    CHECK(b4q_wifi_wait(0,60000)>b4q_wifi_wait(1,60000));
    CHECK(b4q_wifi_wait(0,0)==4000);
    p.clockwise=1;
    CHECK(!b4q_switch(&p,1,1));
    CHECK(!b4q_contact(&p,g,2,0,CONTACT_MOVE,10,10,&v));
    CHECK(b4q_contact(&p,p.generation,2,0,CONTACT_BEGIN,50,59,&v) && v.x==200 && v.y==50);
    CHECK(b4q_switch(&p,2,1)==1 && p.screen==B4Q_OFF);
    CHECK(b4q_wifi_candidate(0x17cb,0x1103,0x17cb,0x108));
    CHECK(!b4q_wifi_candidate(0x17cb,0x1103,0x17cb,0));
    return 0;
}
#ifdef HOST
int main(void){return panel_tests();}
#endif
