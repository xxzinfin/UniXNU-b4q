# Phase 4 · Flip4 启动交接

> 本页记录基础模拟测试。实机参数、内核构建和 v4 交接的最新记录见 [4E 与 4F](ef/README.md)。下文的硬件假设仅用于原始对照测试。

[单独运行](../Phase4%20启动交接验证.command) · `测试日志`（仅本地） · [上级项目](../README.md)

开发目标为 Galaxy Z Flip4（b4q / SM8475）内屏启动，参考系统为 macOS 27.3 26C5035r，选用 UniXNU 的 XNU 12377.121.6 配置。当前进度为可复现的离线加载器原型。只有 QEMU 版本执行跳转，入口是自己编写的检查程序。没有运行完整 XNU 或 macOS，没有在三星手机上测试。

## 设计选择

三星参考项目的引导头后接 SWEETXNU 段表，使用 608 字节命令行。小米平板方案依赖 UEFI、FAT 卷和 DarwinBoot。本实现从解包后的 UniXNU Payloads 目录取输入，把文件放入连续的测试内存盘，独立适配 ABL 使用的 ARM64 Linux Image 入口。它省去了模拟器中的整套 UEFI 服务，尚未实现三星固件或平板安装包兼容。直接加载路线和 EFI 的内存回收策略不能混用。

| 文件 | 用途 |
|---|---|
| [start.S](start.S)、[entry.c](entry.c) | EL1 入口，从 x0 接收 FDT，检查初始状态并准备参数。QEMU 调用上游 DarwinEnter，b4q 目标只保留检查结果 |
| [board.c](board.c) | 用 libfdt 解析 /chosen、64 位内存范围、保留区和内屏启动画面。拒绝未解析的动态保留区、错机型、内存重叠 |
| [b4q-early.dts.in](b4q-early.dts.in)、[b4q_profile.py](b4q_profile.py) | 使用 UniXNU 的 macOS 配置生成 Apple Device Tree，独立读回八个 CPU 标识、PSCI、GICv3、19.2 MHz 时钟和虚拟定时器。早期只启用一颗 CPU |
| [pack.py](pack.py) | 保留 Mach-O、ADT、数据盘、TrustCache、GPU 附件和根策略各自的内容，转换成项目内部的 B4QMAC01 格式 |
| [launch.c](launch.c)、[extract.py](extract.py) | 编译固定版本 DarwinBoot 的 Mach-O、ADT、TrustCache 和布局函数，按 16 KiB 对齐写入模拟内存，传入 1080 × 2640、每行 4320 字节的显示参数 |
| [abi.c](abi.c) | 编译时对照苹果头文件和 DarwinBoot，校验结构大小、对齐、各字段偏移与长度。仅屏蔽头文件里与该结构无关的两条私有 include |
| [probe.S](probe.S)、[cases.py](cases.py) | 在独立 ARM64 代码中检查入口和内容，另用 Mac 进程测试高地址、边界与错误路径 |

## 复现与判断

在 Flip4-macOS 目录执行下列任一命令。所有编译输出均在 build 下，测试使用本地源码，不启动 ADB。

```sh
./'Phase4 启动交接验证.command'
./离线验证.command
```

- Mac 原生的 30 项检查使用 AddressSanitizer 和 UndefinedBehaviorSanitizer。使用的是合成的 [b4q FDT](b4q-reference.dts)，其中 3 GiB 连续窗口只为验证 4 GiB 以上的地址不会被截断。测试日志中的地址不能用作真机刷写参数。
- QEMU TCG 使用 virt、Cortex-A76、768 MiB 内存和单 CPU。依次对无效入口、格式损坏的 TrustCache 和超出空闲范围的内存请求返回 MACHO、TRUST 和 WINDOW。最后一个场景真正执行 DarwinEnter，再由模拟的 Mach-O 入口输出 PASS。模拟器没有仿真三星屏幕、GPU、UFS、PMIC 或高通的安全固件。
- 日志中的 GPU 和 root 仅表示附属文件地址、长度及头部交接正确。测试附件为构造数据，未验证签名、加载 GPU 驱动或挂载系统卷。运行时的根策略认证仍由适配后的 XNU 承担。
- `b4q-plan.elf`（仅本地） 只供调试器检查，未包含 DarwinEnter 或 UFS 写入逻辑。qemu.bin 和所有 synthetic 文件均为模拟器输入，无一是手机启动包。

## 基础模拟阶段的待验证条件

1. 对照本机启动时的 FDT、内存保留表、加载地址、当前固件和启动分区备份。参考树使用 samsung,b4q 与 qcom,sm8475，实际三星标识或内存节点不同会被拒绝。Android 的运行时设备树不能完整代替 ABL 原始交接记录。
2. 验证三星引导时的执行级、缓存、显示缓冲和实际内存所有权。引用的高地址范围来自其他设备记录。先确认可恢复路径，再决定真机入口设计。当前设备目标没有开放交接跳转。
3. 构建 b4q 的 UniXNU 内核，落实 XNU 平台驱动、时钟与中断、存储、真实系统输入及信任策略。还没有构建完整 XNU、适配三星启动镜像或验证从固件到系统桌面的过程。若实际内存存在多个不连续的区间，需先实现多区间排除或使用经过适配的 UEFI 内存映射。
4. 先解决早期内屏日志与异常定位，再验证图形、触摸和休眠。当前不依赖外接视频。

## 依赖和来源

- [DarwinBoot](https://github.com/UniXNU/DarwinBoot/tree/e27fa7b0708023282b7bc9850e2b913efe96b51c) 和 [dtc](https://github.com/dgibson/dtc/tree/5373dcc123987cc200f1028f695521c83b47be71) 的修订见 [deps.lock](deps.lock)。只读使用两个仓库，提取出的临时代码存放在 build。许可证随原仓库保留。
- [UniXNU 6a8a363](https://github.com/UniXNU/UniXNU/tree/6a8a363) 沿用小米完整构建的默认核心版本。源码子集位于 sources/UniXNU-adt，Git 文件对象 ID 见 [adt-files.lock](adt-files.lock)。生成器每次产生新的随机种子，测试比较字段而非整文件。
- [Apple XNU arm64 boot.h](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/pexpert/pexpert/arm64/boot.h) 以原文件形式保存在 sources/XNU-12377，编译时核对 Git 文件对象 ID。4E 另行使用完整 XNU 源码。
- [Flip4 硬件参考](https://github.com/vizPilot/ios-b4q/blob/e371bdc41085e45f8f65d2e97eaf2fe69c9e1cce/docs/b4q-hardware.md) 和 [UniXNU 设备树规范](https://unixnu.com/porting/device-tree)。迁移时请保留整个 sources，父仓库忽略该目录。
