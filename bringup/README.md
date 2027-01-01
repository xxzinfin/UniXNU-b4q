# Flip4 b4q · Phase 5C 至 8

所有输出都用于本地研发。没有 Odin 刷入包。DP Out 由独立工程跟进，本目录只处理手机本身和 QEMU。

## 复测

- 在工程根目录运行 `bash 'Phase5-8 离线验证.command'`。结果写入 `check.log`（仅本地）。成功退出表示完成回归检查和到达指定里程碑。日志中的 INCOMPLETE 记录后续内核失败，不能据此认定系统已经启动。
- 在这台已授权、启动版本匹配的 Flip4 上运行 `bash 'Phase5-8 真机进程验证.command'`。脚本先只读核对 Android 型号、引导程序、设备树和保留区。临时程序以 shell UID 2000 在进程私有内存中做解析和计算，用完删除。没有物理内存映射、启动跳转或分区写入。 `测试记录目录`（仅本地）
- 依赖本机 Phase 4E/F 产物、临时 XNU SDK、锁定的源码和 private 中的只读采样。临时目录被清理后，先按 [4E 说明](../phase4/ef/README.md) 重建，再运行 4EF 验证。首次创建空白 APFS 镜像需要 macOS 磁盘镜像服务。仅在这份新建镜像上验证块读取。测试密钥在临时目录生成，结束销毁。
- 启动材料和真实设备数据保留在忽略目录。不要发布 private、build、恢复镜像、设备树原件或系统标识符。

## 5C 与 5D

[display.c](display.c) 使用 ios-b4q 的字库和控制台。只有 QEMU 的保留区、分辨率、像素深度和步幅全部匹配才允许写入。用 QMP 导出模拟帧缓冲，`画面`（仅本地） 显示跳转前的参数。真实 ABL 留下的像素格式、步幅和面板刷新仍待确认。原 b4q-plan 仍不跳转。

[threads.py](threads.py) 使用本机 IOPlatformExpert 对应的 XNU 对象重新链接独立测试内核，通过 XnuPrelink 解析无导入的 arm64e 格式 7 指针。转成 XNU 原生 __thread_starts 格式，保留需签名指针交给内核处理。原 4E 内核与备份不变。[adt.py](adt.py) 仅为模拟机重设 GIC 地址和 PSCI 调用方式，两个目标都补齐 XNU 查找中断父节点使用的 AAPL,phandle。

QEMU 单核运行，虚拟时间按指令推进，使用合成的磁盘及附属数据。已观察到 XNU 的 arm_init、SecureDTInit、pmap_bootstrap、kernel_bootstrap_thread 和 IOKit 平台初始化。未注册 corecrypto 的基线在平台 UUID 初始化时发生 Data Abort，FAR 0x28，随后进入 panic。 `基线回溯`（仅本地） · `最近一次执行的函数轨迹`（仅本地） · `停机寄存器`（仅本地）

### 当前停止位置

默认验证使用 UniXNU feeds.toml 固定的[第三方 corecrypto 参考快照](https://github.com/ONLYA/corecrypto-2023/tree/11fba65b12d8830630e248dfa8344caf8b065f26)，只用于本地模拟。没有对照 Apple 官方归档认证这个快照。529 个 C 文件完成两次构建，隔离同名符号后与内核共享的全局名称从 64 个降至 0。用上游注册补丁和标准 POST 构建步骤处理测试内核，未关闭启动自检。QEMU 的 machine-timeouts/global-scale 设置为 100，给 TCG 多留调试时间。手机用的 ADT 没有这个配置。

当前 `QMP 读数`（仅本地） 显示服务初始化返回 0，内核已走过 IOKit 平台 UUID 初始化。随后在 [kern_trustcache.c 第 129 行](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/bsd/kern/kern_trustcache.c#L129) 因缺少 Image4 服务触发 panic。紧接着的 DebuggerTrap 是 panic 处理路径。内核在检查 AMFI 之前已停机。当前测试内核不包含 AppleImage4、AMFI 和系统卷，不能启动 macOS。

[system.py](system.py) 从 [目标配置](https://github.com/UniXNU/UniXNU/blob/6a8a3639b16b2bae452034e3701b03d8d9a4b111/profiles/os/macos-27.3-26C5035r/profile.toml) 读取 Mac17,11 / 26C5035r 的摘要和依赖。`缺项报告`（仅本地） 列出内核缓存、设备树、信任材料与卷。检查对象为 private/system/26C5035r/ 下解压好的 kernelcache.decompressed、os.img、systemos.img 和 app.img。仅检查这四个文件的 SHA-256 和已匹配缓存内的六个关键模块。其余组件是清单，完整预链接、信任链和文件系统仍待验证。

## 6 · 只读存储

[blocks.c](blocks.c) 核对 4096 字节逻辑块、主 GPT 头和表的 CRC、LBA 范围、重叠与分区名。sda22、25、26、27、36 分别对应 vbmeta_system、boot、recovery、vendor_boot、dtbo，sde20 对应 vbmeta。逐一与 sysfs 的 512 字节单位以及备份大小、SHA-256 交叉验证。未读取备用 GPT，也未把 Android 分区作为目标系统卷使用。

[verified.py](verified.py) 运行 VerifiedRoot 的 C 实现和 OpenSSL 测试，另对 Mac 创建的 128 MiB APFS 文件验证 NXSB 及全部 4 KiB 块。未实现 XNU 的 UFS 控制器接管、APFS 挂载和系统卷启动。空白文件没有 macOS 用户空间。

## 7 · GPU 和显示

[gpu.py](gpu.py) 复用 4E 内核的编译参数。Turnip 核心、ArmSmmu4K、AdrenoPM4 在 libTurnipCore.a，YudiTurnipA730 在 libYudiReference.a，均检查 arm64e 和部署目标。参考代码仍有 3 处整数符号转换警告，模拟内核链接保留了混用 SDK 和段排序警告。两个归档都没有装入启动内核。小米板级配置、GMU 固件、IOMMU 流 ID 和电源时序不能直接用在三星上。

[scanout.cpp](scanout.cpp) 在 GopFramebuffer 接口和 YudiDpu81Backend 的模拟寄存器上验证两个面板的线性 BGRA、鼠标跨区和边界。分屏方式是测试假设。尚未在手机提交 GPU 命令、启动 Metal 或 WindowServer。

## 8 · 外设

[panel.c](panel.c) 根据 SW_LID 选择屏幕，切换或休眠时返回待取消触点位图，通过事件代次丢弃迟来的触摸。内屏十点坐标 0–4094，外屏两点坐标 512 × 260，旋转方向可配置。外屏旋转尚未实测。没有读取用户手势。主机触控测试采用 Homebrew LLVM 的 ASan 和 UBSan，复测通过。I2C 上报、HID 事件注入、霍尔传感器中断和电源切换仍待接入。

WLAN 以 wlan0 的 PCI 17cb:1103 和子系统 17cb:0108 作候选过滤，复用了 YudiStandbyPolicy 的轮询间隔。未加载无线固件、配置射频或开启 DMA。ArmCpu 两套主机测试覆盖 PSCI 空闲和休眠策略。真机深度休眠保持关闭。

## 依赖

UniXNU 提交 6a8a3639b16b2bae452034e3701b03d8d9a4b111 指定的 [AdrenoPM4](https://github.com/UniXNU/AdrenoPM4/tree/282606b528b2595bc4274ea7490b62b323f35a5f)、[XnuPrelink](https://github.com/UniXNU/XnuPrelink/tree/0ac4483f0ae82dda136c6fb831e43ddeb7924c30) 与 [VerifiedRoot](https://github.com/UniXNU/VerifiedRoot/tree/974f043d0c71ba2e60331483a41c6c6d35274ee3) 已放入 sources。见 [摘要](sources.sha256) 和 [原仓库清单](../sources.lock)。
