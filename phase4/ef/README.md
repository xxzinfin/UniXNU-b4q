# Flip4 b4q · 4E 内核与 4F 启动交接

本地实验构建，只供 Mac 上验证。实验镜像不能刷入。已在 Android 普通用户进程测试加载器，未启动 XNU。详见 [真机内存和恢复记录](../live/README.md)。参考目标为 UniXNU 的 macOS 27.3（26C5035r）配置。这一版先解决内核编译和早期平台交接，产物标识为 Darwin 25.5.0。

## 运行

- [Phase4E 内核重建](../../Phase4E%20内核重建.command) 从归档解包，构建头文件、内核、平台驱动，再执行全部交接测试。为兼容 XNU 的路径限制，编译在每次新建的 /private/tmp/b4q-sdk.* 目录完成，最终产物复制到 build/4ef。工作路径记录在 build/4ef/sdkdir。每次重建会保留约 400 MiB 的增量编译目录。
- [Phase4EF 构建验证](../../Phase4EF%20构建验证.command) 使用已链接的内核，重新编译交接程序，回放本机备份并执行 QEMU。两条命令均不访问 ADB。请保留 sources、build/4ef/downloads 和本机 private/4ef、private/4f-live，缺失输入时检查会失败。
- `构建日志`（仅本地） · `验证日志`（仅本地） · `内核摘要`（仅本地） · `备份摘要`（仅本地）

## 4E

采用 [Apple XNU 12377.121.6](https://github.com/apple-oss-distributions/xnu/tree/ac9718fb1af618d5ce8678d0dc6e8a58f252216f) 和 [UniXNU](https://github.com/UniXNU/UniXNU/tree/6a8a3639b16b2bae452034e3701b03d8d9a4b111) 的部分平台、16 KiB 页和 macOS 目标补丁。BCM2837 是沿用的 UniXNU 机器配置名。实际目标为 arm64e，iOS 27 链接平台，XNU_TARGET_OS_OSX。实际补丁清单见 [headers.sh](headers.sh)，归档和旧版 TrustCache 头摘要见 [inputs.sha256](inputs.sha256)。

本机没有 iPhoneOS SDK。用 macOS 26.1 SDK、开源 iig-port、Apple Clang、MIG 和 UniXNU 的 TargetConditionals.h 构建。先生成内核自己的 IOPlatformExpert 编译记录，再用固定版本的 [ArmCpu](https://github.com/UniXNU/ArmCpu/tree/42c850d574d20ad2f4e0eda483b2238875b57111) 与 [ArmDTPlatform](https://github.com/UniXNU/ArmDTPlatform/tree/e8bd8d5de395c6cbc00d762c1bef57dbd15a448d) 重编和链接。驱动构建保留 -Werror，移除 Apple Clang 不识别的一项诊断选项。内核本身为开发构建，未按无警告标准验收。链接器有预链接段排序警告，日志保留。

- `内核`（仅本地） 和 `保留符号版本`（仅本地） 均为 Mach-O。检查未解析符号、入口、平台驱动与 SecureDT 符号。内核版本字符串可能含本机用户名和构建路径。
- [早期电源策略](early_cpu.py) 仅修改临时副本。缺少其他设备的面板状态、GPU 调度与休眠提供者，停用平台休眠和 PSCI 深度空闲。CPU 启动、GICv3、架构定时器保留。早期参数只启用一个 CPU。
- 还未集成完整 Darwin 26 系统调用及 KPI 补丁、系统卷、存储、图形、签名信任材料和系统扩展预链接。独立内核链接通过不能证明 macOS 用户空间兼容。

## 4F

实机 Android 14，设备代号 b4q，SM8475。Android、vendor 和 ODM 属性均为 SM-F7210，ro.boot.em.model 为 SM-F721N，bootloader 为 F721NKSS3FXE5。固件选择仍需确认。观察到 ro.boot.flash.locked=0、orange 和 su 的 uid=0。boot、vendor_boot 各 96 MiB，dtbo 16 MiB。三分区及 live.raw 都已在 Mac 和设备端逐个比对 SHA-256。备份对应当前已 Root 状态，不能当作原厂恢复包或整机备份。private 内可能含唯一标识与启动参数，应留在本机。

- 启动头实测为 v4，单个 vendor ramdisk，5 个 DTB 和 10 个 DTBO 条目。布局参考 [Android vendor boot](https://source.android.com/docs/core/architecture/bootloader/vendor-boot-partitions) 与 [bootconfig](https://source.android.com/docs/core/architecture/bootloader/implementing-bootconfig)。匹配 qcom,cape-mtp、qcom,cape 时，额外校验三星 B4Q 型号、msm-id 和 board-id。不会只凭通用 SoC 名接受设备。
- DSI-1 为 1080 × 2640，报告 120、96、60 Hz，DSI-2 为 260 × 512、60 Hz。Adreno730v3 为 0x07030002。内屏 splash 位于 0xb8000000，大小 0x02b00000。4320 字节行距、像素格式和启动时面板所有权尚未验证。定时器 PPI 11 的三星原始标志为 0xff08，现有 ADT 使用归一化值 4，仍需实机验证触发方式。
- 将内核放进通用内存盘并沿用原始起点 0xb69bb000 会越过 splash 起点。改用 [内嵌布局](embed.py)，将内核载荷放到加载器栈后，计入 Linux Image 的 image_size。保留原 initrd 区间。`b4q-plan-v4.fixture`（仅本地） 只含检查入口、真实内核、模拟附件和等长空白 ramdisk，缺少真实系统、签名与手机跳转逻辑，禁止刷入。
- 使用未修改的实机 FDT 和本次启动的 CMA、memblock、iomem 记录回放。仅限规划模式识别三个指定动态内存池，保留高端 2016 MiB，物理写入路径仍拒绝未解决的动态范围。Android 上的 保留表 不能保证下次启动的内存归属。
- QEMU 执行 DarwinEnter 后运行苹果 SecureDT 解析代码。Mac 和 Flip4 的 Android 进程都已解析和拷贝真实内核。没有跳转到内核入口或操作面板，没有刷写或重启手机。
