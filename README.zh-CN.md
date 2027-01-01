# UniXNU-b4q · 三星 Galaxy Z Flip4

[English](README.md) · [Flip4 移植源码](https://github.com/xxzinfin/xiaomi-pad6max-macos/tree/db526459ddff34bf8a5f358d0e4f909244585a6e/b4q) · [来源与许可](UPSTREAM.md) · [开发记录](LAB.zh-CN.md)

我们在尝试把小米平板 6 Max 上的 macOS 移植成果复用到同为骁龙 8+ Gen 1 的 Flip4。目标是先在展开的 **1080 × 2640 内屏**看到早期启动日志。暂不适配外屏。

**当前最远进度是 QEMU 中的 `IOFindBSDRoot`。** macOS 27.3（26C5035r）开发内核进入 BSD 后等待根设备。测试用的是模拟盘，没有挂载 macOS 根卷。真机仅在 Android 用户态检查过内核段解析和复制，未运行 XNU，内屏尚未点亮。[查看本次模拟记录摘要](evidence/qemu.json)

**请勿刷入。** 没有可用的 Flip4 系统包。上游小米安装器、分区布局、固件和发布镜像均不适用于这台手机。实测机引导版本指向 F721N，系统属性为 F7210，不能只凭 Android 型号判断兼容性。

## 不接手机就能跑的检查

准备 Git、Python 3.9 或更高版本及 C11 编译器。克隆后可断网运行，无需下载子模块或 Apple 镜像。

```sh
git clone https://github.com/xxzinfin/UniXNU-b4q.git
cd UniXNU-b4q
python3 -B tools/public_check.py
```

脚本先跑六项模拟设备识别检查，再从[移植补丁](patches/yudi-b4q-inner.patch)提取代码，在临时目录编译并运行 UFS、EFI、触控和 A730 自检。所有读写回调都在主机内存里运行。该命令不会启动 XNU。

用 `git submodule update --init sources/b4q-macos` 取得完整移植分支。再次运行自检时会比对补丁和子模块。完整内核重建还依赖 Apple Silicon Mac、SDK、固定版本的上游代码、Apple 系统组件和本机采集数据。根目录的 .command 是原实验室入口，部分会通过 USB 访问手机，使用前请先阅读[环境和操作范围](LAB.zh-CN.md)。

## 想参与可以从哪里开始

| 方向 | 已完成的检查 | 还缺什么 |
| --- | --- | --- |
| [启动交接](phase4/README.md) | 参数布局、模拟设备树及 Android 进程内复制 | 核对实际引导版本、内存归属和固件交接 |
| [内屏](bringup/README.md) | 缓冲区边界和坐标映射 | 确认启动帧缓冲地址、行跨度、颜色顺序与扫描方向 |
| [UFS](https://github.com/xxzinfin/xiaomi-pad6max-macos/blob/db526459ddff34bf8a5f358d0e4f909244585a6e/b4q/inner/ufs.c) | READ(10)、模拟介质变化和根布局解析 | 接入真正只读的块设备，让 XNU 发现根卷 |
| [GPU](https://github.com/xxzinfin/xiaomi-pad6max-macos/blob/db526459ddff34bf8a5f358d0e4f909244585a6e/b4q/inner/gpu.c) | 16 KiB 到 4 KiB 页映射、回收与 PM4 空操作 | GMU、电源、固件、SMMU 和真实中断 |
| [STM 触控](https://github.com/xxzinfin/xiaomi-pad6max-macos/blob/db526459ddff34bf8a5f358d0e4f909244585a6e/b4q/inner/stm.c) | 十指事件、坐标、合盖取消及过期事件 | QUP I²C、IRQ 和 IOHID 投递 |

[USB-C 外接显示](external-display/README.md) 是独立实验。观察到协商和 HPD，尚未确认原生 DP 画面。USB 镜像也不能证明 DP 输出可用。

欢迎在 [Issues](https://github.com/xxzinfin/UniXNU-b4q/issues) 留下可复现的最小案例、提交版本和测试环境。请注明是在主机、QEMU、Android 进程还是真机原生环境运行。不要上传设备序列号、原始日志、分区备份、设备树、密钥或固件。
