#pragma once
#include <stdint.h>
enum { B4Q_OFF, B4Q_INNER, B4Q_COVER };
enum { CONTACT_BEGIN, CONTACT_MOVE, CONTACT_END };
typedef struct { uint32_t active, generation, screen, clockwise; } Panel;
typedef struct { uint32_t x,y; } Pixel;
uint32_t b4q_switch(Panel *,unsigned lid,unsigned awake);
int b4q_contact(Panel *,unsigned generation,unsigned screen,unsigned slot,
                unsigned phase,unsigned x,unsigned y,Pixel *);
int b4q_wifi_candidate(unsigned vendor,unsigned device,unsigned subvendor,unsigned subdevice);
unsigned b4q_wifi_wait(unsigned screen,uint64_t idle_ms);
int panel_tests(void);
