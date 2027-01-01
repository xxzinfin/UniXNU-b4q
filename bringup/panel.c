#include "panel.h"
#include "YudiStandbyPolicy.h"
// SW_LID=1 selects the cover. Return the contacts the caller must cancel on the old surface.
uint32_t b4q_switch(Panel *p,unsigned lid,unsigned awake) {
    unsigned screen=awake!=1 || lid>1?B4Q_OFF:lid?B4Q_COVER:B4Q_INNER;
    if(p->screen==screen)return 0;
    uint32_t cancel=p->active;
    p->active=0;
    p->generation++;
    p->screen=screen;
    return cancel;
}
int b4q_contact(Panel *p,unsigned generation,unsigned screen,unsigned slot,
                unsigned phase,unsigned x,unsigned y,Pixel *out) {
    if(generation!=p->generation || screen!=p->screen ||
       (screen!=B4Q_INNER && screen!=B4Q_COVER) || phase>CONTACT_END ||
       slot>=(screen==B4Q_INNER?10u:2u))return 0;
    unsigned mask=1u<<slot;
    if((phase==CONTACT_BEGIN)==!!(p->active&mask))return 0;
    if(phase==CONTACT_END){p->active&=~mask;return 1;}
    if(!out)return 0;
    if(screen==B4Q_INNER) {
        if(x>4094 || y>4094)return 0;
        *out=(Pixel){(x*1079+2047)/4094,(y*2639+2047)/4094};
    } else {
        if(x>511 || y>259 || p->clockwise>1)return 0;
        *out=p->clockwise?(Pixel){259-y,x}:(Pixel){y,511-x};
    }
    p->active|=mask;
    return 1;
}
// PCI identity only. No RF, SMMU, DMA, or platform power operations.
int b4q_wifi_candidate(unsigned v,unsigned d,unsigned sv,unsigned sd) {
    return v==0x17cb && d==0x1103 && sv==0x17cb && sd==0x108;
}
unsigned b4q_wifi_wait(unsigned screen,uint64_t idle_ms) {
    return yudi_standby_wifi_idle_wait_us(screen==B4Q_OFF,idle_ms);
}
