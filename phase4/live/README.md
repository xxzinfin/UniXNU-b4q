# Flip4 真机进程验证与恢复准备

`真机运行记录`（仅本地） · `Mac 和 QEMU 验证记录`（仅本地） · [内核构建记录](../ef/README.md)

## 实测结论

目标为 b4q，系统 Android 14，bootloader F721NKSS3FXE5，Android 内核 5.10.198，页大小 4096。使用 ADB 和 su 读取本次启动的 FDT、/proc/iomem 和内存统计。CMA 和 memblock 来自独立且不传播的挂载命名空间，读取时 debugfs 挂载点已设为只读，结束后卸载。没有修改内核参数。

[检查程序](phone.c) 以 shell UID 2000 在手机 ARM64 处理器执行，只有 stdin、stdout、getuid 和 exit 四种系统调用。数据通过 USB 输入，静态链接的可执行文件用完删除。本次验证了错误输入拒绝、真实 XNU Mach-O 段解析和复制、boot_args 与 Apple SecureDT 的 CPU、PSCI、GIC、时钟参数。3 GiB 是地址规划，实际拷贝在 32 MiB 进程缓冲中完成。测试没有执行内核入口、访问物理地址、写入屏幕或切换启动环境。

## 动态内存池

Linux 的 [reserved memory 分配逻辑](https://github.com/torvalds/linux/blob/v5.10/drivers/of/of_reserved_mem.c) 会按 size、alignment、alloc-ranges 选择运行时地址。直接拿允许范围当成当前占用范围会误报冲突。原始 FDT 没有被修改。

| 内存池 | 起点 | 大小 | 依据 |
|---|---|---|---|
| demura_heap_region | 0x94a800000 | 40 MiB | 本次 CMA 页框和上次启动日志一致 |
| va_md_mem_region | 0x94d000000 | 16 MiB | 本次 CMA 页框和上次启动日志一致 |
| rbin | 0x94e000000 | 800 MiB | 条件推算。假设该池连续、在 memblock 已保留范围内、与 CMA 不重叠，按 32 MiB 对齐枚举得唯一位置。未直接读出基址 |

[memory.py](memory.py) 核对 43 段 memblock 和 14 个 CMA 池，以及当前 Linux 保留区、内存节点和静态预留。规划窗口为 [0x841004000, 0x901004000)，另从 0x902000000 至 0x980000000 整段排除，共 2016 MiB。内存池尺寸、允许范围、对齐、扩展配置和板号变化会使当前计划失效。未将推算的地址用作写入许可。严格路径仍会返回 WINDOW。下一次开机时需要重新采集，新启动的 FDT、设备和内存映射无法沿用当前证明。

## 复现

先运行 [离线构建和验证](../../Phase4EF%20构建验证.command)，再使用 [真机进程验证](../../Flip4%20真机进程验证.command)。第二条会核对设备代号、固件、FDT、iomem、输入内核和临时 ELF。手机重新启动或设备树变化后会停止。Mac 私有记录保存在 private/4f-live，勿公开。

## 回退准备

`Windows 恢复备份 ZIP`（仅本地） 仅含原状态 boot 的单分区 tar、校验文件、说明和校验脚本。压缩包解到 Windows 后运行 VERIFY_ONLY.cmd 即可检查 tar 的 SHA-256。脚本不调用 Odin，不连接手机。Mac 已核对 ZIP、tar 和 boot.img 内容，未在 Windows 运行脚本，也未实测 Odin 的兼容性。不要用作启动实验包。

已重新读取 boot、vendor_boot、dtbo、recovery、vbmeta、vbmeta_system 和设备树的 SHA-256，全部与 Mac 备份相符。恢复包只覆盖 boot。备份含当前 Root 状态，不含原厂整包或用户数据。Android 型号 SM-F7210 与启动报告 SM-F721N 不同。recovery 的压缩内存盘含标准 Android recovery、fastbootd 和 adbd，未发现 TWRP 或 OrangeFox 标识。当前内核没有启用 KEXEC 和 KEXEC_FILE。未验证可用的临时启动方法，暂未进入下载模式。下一步应在 Windows 先核对驱动、下载模式识别、设备真实型号和可用的恢复固件，保留用户数据备份。物理启动测试需要单独授权。
