// Host only. Reuse upstream fake MMIO; no DPU register access on the device.
#define main yudi_reference
#include "yudi_dpu81_backend_host_test.cpp"
#undef main
static void panel(unsigned w,unsigned h,unsigned hz) {
    MockMmio m{};
    resetGlobal(m);
    m.mdss[kMdssUbwcDecHwVer/4]=0x40000000;
    m.mdp[(kPipeBases[0]+kSsppSrcFormat)/4]=0x236ff;
    m.mdp[(kPipeBases[0]+kSsppSrcUnpackPat)/4]=0x03020001;
    const auto *ops=yudi_dpu81_backend_ops();
    assert(ops->start(ops->context,w,h,hz));
    native_dpu::LayerDesc frames[2]{};
    auto &f=frames[0];
    f.active=true;
    f.format=native_dpu::kFmtBgra8;
    f.stride=4*w;
    f.geom={0,0,w,h,0,0,w,h};
    f.iova=0x14000000;
    auto &cursor=frames[1];
    cursor.active=true;
    cursor.format=native_dpu::kFmtBgra8;
    cursor.iova=0x16000000;
    cursor.geom={0,0,64,64,w/2-20,100,64,64};
    cursor.stride=256;
    assert(ops->canScanout(ops->context,frames,2));
    assert(ops->presentWithBackground(ops->context,frames,2,0xff000000,false,nullptr));
    assert(m.mdp[(kPipeBases[4]+kSsppSrcSize)/4]==((64u<<16)|20u));
    assert(m.mdp[(kPipeBases[5]+kSsppSrcSize)/4]==((64u<<16)|44u));
    assert(m.mdp[(kPipeBases[0]+kSsppSrcYstride0)/4]==4*w);
    f.stride--;
    assert(!ops->canScanout(ops->context,frames,2));
    f.stride++;
    cursor.geom.dy=h-63;
    assert(!ops->canScanout(ops->context,frames,2));
    assert(ops->blank(ops->context,true));
    printf("PASS DPU81 mock %ux%u @ %u, linear BGRA, crossing cursor, bounds checks\n",w,h,hz);
}
int main(){
    if(yudi_reference())return 1;
    panel(1080,2640,120);
    panel(1080,2640,60);
    panel(260,512,60);
}
