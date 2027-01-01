// Runs in the diagnostic process after SecureDT has accepted the board ADT.
extern int panel_tests(void);
extern int b4q_partition(const uint8_t *,size_t,uint64_t,unsigned,const char *,uint64_t *,uint64_t *);
extern int b4q_nx(const uint8_t *,size_t,uint64_t);
static void more_tests(void) {
    expect("/arm-io/intc","AAPL,phandle",&(uint32_t){1},4);
    expect("/arm-io/timer","interrupt-parent",&(uint32_t){1},4);
    if(panel_tests())finish(11,"FAIL panel tests");
    say("PASS board ADT interrupt parent, touch/fold/power vectors, Wi-Fi PCI filter\n");
    uint8_t *p=input;
    read_all(p,12288*2+4096);
    uint64_t start,count;
    if(!b4q_partition(p,12288,124785664,25,"boot",&start,&count) ||
       start!=158720 || count!=24576 ||
       !b4q_partition(p+12288,12288,163840,20,"vbmeta",&start,&count) ||
       start!=57806 || count!=32)finish(12,"FAIL GPT");
    p[16]^=1;
    if(b4q_partition(p,12288,124785664,25,"boot",&start,&count))finish(13,"FAIL GPT CRC");
    if(!b4q_nx(p+24576,4096,128u<<20))finish(14,"FAIL APFS");
    say("PASS two captured GPTs, CRC negative control, scratch APFS NXSB in process RAM\n");
}
