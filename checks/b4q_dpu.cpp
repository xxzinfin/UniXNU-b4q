// Host-only reuse of the mock registers in the SM8475 test harness.
// Width/height supplied at runtime. This does not describe Samsung's panel timing.
#define main yudi_reference_main
#include "yudi_dpu81_backend_host_test.cpp"
#undef main

int main() {
    MockMmio m;
    resetGlobal(m);
    const auto *ops = yudi_dpu81_backend_ops();
    m.mdss[kMdssUbwcDecHwVer/4] = 0x40000000u;
    assert(ops->start(ops->context, 1080, 2640, 60));
    assert(gDpu81.width == 1080 && gDpu81.height == 2640 && gDpu81.refreshHz == 60);
    native_dpu::LayerDesc layers[2]{};
    auto &base=layers[0];
    base.active=true;
    base.format=native_dpu::kFmtBgra8;
    base.stride=4320;
    base.iova=0x14000000u;
    base.geom={0,0,1080,2640,0,0,1080,2640};
    base.surface={0x95000000ULL,0x95001000ULL,0x95ae0000ULL,base.iova,2785u,1u,0x95000000ULL};
    auto &cursor=layers[1];
    cursor.active=true;
    cursor.format=native_dpu::kFmtBgra8;
    cursor.stride=256;
    cursor.iova=0x16000000u;
    cursor.geom={0,0,64,64,508,100,64,64};
    cursor.surface={0x92000000ULL,0x92001000ULL,0x92003000ULL,cursor.iova,4u,2u,0x92000000ULL};
    assert(ops->canScanout(ops->context,layers,2));
    assert(ops->presentWithBackground(ops->context,layers,2,0xff000000u,false,nullptr));
    for (int i=0;i<2;i++) {
        assert(m.mdp[(kPipeBases[i]+kSsppSrcSize)/4]==((2640u<<16)|540u));
        assert(m.mdp[(kPipeBases[4+i]+kSsppSrcSize)/4]==((64u<<16)|32u));
    }
    puts("PASS  Mock DPU 8.1 accepted 1080x2640 @ 60 with linear BGRA + cursor across the simulated split.");
}
