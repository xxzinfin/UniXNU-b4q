# Galaxy Z Flip4 原生 macOS · Mac 端准备

> 这是完整开发环境的历史记录。仅运行公开自检请看 [快速开始](README.zh-CN.md)。文中的备份、系统输入与构建目录仅保留在开发机。

本轮目标是让展开的 Flip4 靠内屏完成早期调试。参考系统采用小米平板 6 Max 项目使用的 macOS 27.3（26C5035r）与 XNU 12377。已只读核对设备与 Root，六个分区及设备树分别保存于 private/4ef 和 private/4f-live。没有可供刷入的系统包。

## Yudi → B4Q 移植

[分支说明和构建记录](https://github.com/xxzinfin/xiaomi-pad6max-macos/blob/db526459ddff34bf8a5f358d0e4f909244585a6e/b4q/README.md) · [离线验证](Yudi-B4Q%20移植验证.command) · `本机日志`（仅本地） · [QEMU 摘要](evidence/qemu.json)

[内屏版 UFS、GPU 和 STM 触控整合记录](https://github.com/xxzinfin/xiaomi-pad6max-macos/blob/db526459ddff34bf8a5f358d0e4f909244585a6e/b4q/inner/README.md)

使用 6 Max 的预链接流程和 Flip4 源码内核，QEMU 已进入 BSD 并执行到 IOFindBSDRoot。测试盘未挂载 macOS 根卷。原机仅做过 Android 进程测试和参数采集。候选不能直接刷入 boot。

## Phase 5C 至 8（原独立内核基线）

[实现、测试和未完成部分](bringup/README.md) · `离线回归`（仅本地） · `真机进程测试`（仅本地） · `QEMU 帧缓冲`（仅本地）

Mac 上的 QEMU 已运行重新链接的 XNU，越过 IOKit 平台初始化，停在信任缓存初始化缺少 Image4 服务的位置。手机上只运行了 Android 用户态诊断，未接管硬件或执行 XNU。

## Phase 4 进度

已在 Mac 链接 arm64e XNU 开发内核，完成三星 v4 离线交接验证。QEMU 执行苹果 SecureDT 解析模块，完整内核已在 Mac 和 Flip4 的普通 Android 进程中完成解析、复制验证。实机内存保留、三星固件交接和内屏点亮仍待验证。[4E 与 4F 实测记录](phase4/ef/README.md) · [实现与测试边界](phase4/README.md) · `本轮日志`（仅本地）

[真机测试及恢复记录](phase4/live/README.md) · `手机测试日志`（仅本地） · `Windows 恢复备份`（仅本地）

## 运行入口

- [Flip4 真机进程验证](Flip4%20真机进程验证.command) 针对当前已核对的这次启动。通过 USB 读取设备树和保留表，临时运行非 Root 检查程序，退出后删除临时程序。不会刷机。

- [重建 4E 内核](Phase4E%20内核重建.command) 从本地源码编译并自动运行 4F。已有内核时可直接执行 [4EF 构建验证](Phase4EF%20构建验证.command)。两项均使用本机备份，不访问手机。

- [Phase4 启动交接验证.command](Phase4%20启动交接验证.command) 单独编译和运行 30 项主机检查、4 个 QEMU 场景及 XNU 参数结构检查。完整离线验证也包含此项。

- [离线验证.command](离线验证.command) 在本机重新编译测试，写入 `build/check.log`（仅本地），不访问手机。使用现有 Apple Command Line Tools、SDK 26.1、Homebrew Python 3.13、dtc、LLVM、LLD。路径按本机 Apple Silicon 环境设置。
- [连接后只读检查.command](连接后只读检查.command) 供以后通过 USB 调试连接时使用。只接受单台已授权、代号 b4q 且型号为 SM-F721 系列的设备。脚本读取有限的系统属性、显示尺寸、GPU 型号与修订、Android 页大小、内存总量及部分可见分区名称。未调用 su，未采集序列号、IMEI、分区内容或个人文件。报告仅存入本机 private 目录。属性被隐藏时会留空，修改过机型信息的系统可能无法自动识别。六项模拟检查与本机普通 ADB 读取通过。4EF 的 Root 备份由单独的只读操作取得。

本项目的 sources、build、private 不进入父仓库。迁移工作目录时请保留 sources，单独复制父仓库中的文件无法复现。

## 已完成的离线验证

| 项目 | 本地结果 | 真机仍需验证 |
|---|---|---|
| b4q 引导 | 用 LLVM 交叉链接参考 ELF，检查未解析符号和 C 对象绝对地址引用。用合成设备树验证参数读取 | 三星固件交接和动态内存保留区实际位置 |
| 内屏 | 参考规格为 1080 × 2640、每行 4320 字节。测试缓冲区写入、边界和横屏坐标一一映射 | 实际帧缓冲地址、步幅、颜色顺序、扫描方向及面板供电 |
| SM8475 显示 | 原项目模拟显示测试及自写 1080 × 2640、60 Hz 线性 BGRA 与跨分区光标测试通过 | 三星面板时序、实际管线数、触控与开合状态。模拟中的双管线切分仅作测试 |
| Adreno 730 | 11 个文件的适配补丁能重复应用，C++ 命令队列、模拟 GPU 内核及接口检查通过 | 固件、供电、中断、SMMU、实际 GPU 提交以及 WindowServer |
| macOS 参考代码 | 选取的 8 项上游测试通过，包含设备树、启动参数检查与 GPU 测试 | 完整驱动包及物理设备运行待验证，较新的预链接结果见本文开头 |

macOS SDK 自带编译器首次执行带检查的 DPU 测试未返回，已停掉该进程。改用 Homebrew LLVM 后，两项显示测试均在启用 AddressSanitizer 和 UndefinedBehaviorSanitizer 的情况下完成。引导代码采用禁用跳转表的编译选项，另提供小型 strcmp 以满足无标准库链接。上游源码保持原样。

## 接入真机后的顺序

1. 核实 SM-F7210 系统属性与 SM-F721N 启动信息的差异。已读取启动头、设备树与锁状态。
2. 本机 GPU 修订与参考值 0x07030002 相符。继续确认三个动态保留区及内存所有权。先确定可恢复的同版本三星固件、原厂和当前 Root 启动文件及数据备份。不要复用平板的分区、内存表或安装器。
3. 先设计内屏静态日志与可恢复的启动验证方案。b4q 的参考引导接收 iOS 16 项目自定义的 SWEETXNU 负载，平板的 macOS 路线依赖 UEFI、DarwinBoot 和不同版本的内核，目前已用独立内存盘验证两种接口间的离线转换，真机仍需验证内存和固件交接。三星不具备该平板使用的 fastboot boot 临时启动流程。
4. 先让内屏稳定显示、验证存储只读识别和调试接口，再接入 Metal 与输入。外屏、合盖唤醒、外接显示后置。三星官方规格列出 USB 2.0、无 MHL、无 DeX，本方案不依赖 USB-C 视频输出。

## 源码定位

- [三星规格页](https://www.samsung.com/au/business/smartphones/galaxy-z/galaxy-z-flip4-sm-f721blvfats/) 与 [b4q 硬件资料](https://github.com/vizPilot/ios-b4q/blob/e371bdc41085e45f8f65d2e97eaf2fe69c9e1cce/docs/b4q-hardware.md)。[上游日志](https://github.com/vizPilot/ios-b4q/blob/e371bdc41085e45f8f65d2e97eaf2fe69c9e1cce/NOTES.md) 记录了另一台 SM-F721B 上的 iOS 16 XNU 真机进展，与本项目的 macOS QEMU 结果分开计算。
- [小米 macOS 参考](https://github.com/a414339491-source/xiaomi-pad6max-macos/blob/e2a7c895f39b3beb2853afc6fcd0fd52752d90cc/README.md)、[显示实现](https://github.com/a414339491-source/xiaomi-pad6max-macos/blob/e2a7c895f39b3beb2853afc6fcd0fd52752d90cc/package/YudiDpu81Backend.cpp)、[完整构建版本选择](https://github.com/a414339491-source/xiaomi-pad6max-macos/blob/e2a7c895f39b3beb2853afc6fcd0fd52752d90cc/.github/workflows/build-yudi-selfhosted.yml)。
- [TurnipMetal 主线](https://github.com/yzddmr6/TurnipMetal/blob/0ed185c6b13607e8f5697b3bb485465b33c7b031/README.md) 供对照。v1.0.1 整仓传输中断，改用 GitHub 逐文件取回同一提交的 48 个测试相关文件，记录在 [host-files.lock](host-files.lock)。`本地补丁副本`（仅本地） 仅包含这批文件。完整驱动编译仍需补齐其余源码和固定版本的 Mesa、LLVM。
- [固定提交](sources.lock)。显示接口来自 [UniXNU/GopFramebuffer 526b52c](https://github.com/UniXNU/GopFramebuffer/blob/526b52c/NativeDpuBackend.h)，测试前核对 Git 文件对象 ID。
