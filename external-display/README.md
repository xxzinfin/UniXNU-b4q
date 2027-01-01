# Z Flip4 USB-C 外接显示实验

[Flip4 与 Fold4 的主板、尾插和排线核查](board-check.md) · `本地离线图册，可放大查看`（仅本地）

这台 b4q 可以完成 DP Alt Mode 控制协商。两次插入均无画面。第二次的记录足以确认 Pin C 和 HPD 高电平。原装 msm_drm 会跳过 DP 组件匹配。A/B 离线构建确认打开三星 DP 选项可去掉这段分支。AUX、高速线路和最终输出均未证实。此目录独立于 Phase 4E/F，所有检查均针对 Android。

[Mac 离线复核](../外接显示离线复核.command) · `测试结果`（仅本地） · `插拔状态`（仅本地） · `保留下来的事件`（仅本地）

[本轮源码获取和接口核对结果](source-findings.md) · [Mac 离线源码复核](../外接显示源码复核.command) · [三星源码申请草稿](samsung-source-request.txt)

## 不刷机直接用 Mac 显示

使用 USB 数据线连接 Flip4 和 Mac，解锁手机并允许 USB 调试。一次只开一个入口。显示器可接在 Mac 上，把窗口移过去后全屏即可。

- [独立副屏](../Flip4%20USB%20独立副屏.command)在 Android 创建 1920 × 1080、240 dpi 的临时屏幕。桌面与应用支持由手机系统决定，若没有可用的桌面请改用镜像。退出前保存副屏中的工作。
- [主屏镜像](../Flip4%20USB%20主屏镜像.command)会显示手机主屏，留意个人内容。
- 两个入口均将声音留在手机，关闭剪贴板自动同步，允许 Mac 鼠标键盘操作。关闭窗口退出。客户端是本机项目目录内的 [scrcpy 5.2 官方 Mac 版](https://github.com/Genymobile/scrcpy/blob/v5.2/doc/macos.md)，手机临时服务走 USB 调试，不依赖 Root。

`测试日志`（仅本地）记录了 6 秒的无窗口测试，手机成功创建虚拟屏，Mac 成功解码 1080p 视频。测试未捕获主屏，没有验证交互、桌面、受保护内容、外接显示器或物理 DP 输出。

## 真机证据

本机内核为 5.10.198-android12-9-1522771-abF7210ZCS5FXE5，vendor 为 F7210ZCS5FXE5，引导加载器为 F721NKSS3FXE5。不能仅按 Android 型号选用其他固件。使用同一转接设备翻面插入，手机两次都切到了 USB Host，电源角色为 Sink。下表的秒数来自手机开机时钟。

| 时间 | 观察结果 | 可以确认的范围 |
|---|---|---|
| 1971.37 | CC1、OTG、USB PD，usbpd_type 110 | 第一轮设备已连接。内核日志滚动，第一轮完整 DP 协商未知 |
| 1996.73 至 1996.80 | CC2、DP SVID 0xff01、EnterMode ACK、Pin C、Configure ACK | 第二轮 DP 控制通道协商成功 |
| 1997.30 至 1998.31 | Type-C Manager 发出 LINK_CONF 03，三次 HPD 01 | 手机收到对端热插拔高电平。没有测到主链路数据 |
| 两轮轮询 | 只有 DSI-1、DSI-2 和 Virtual-1 | 约一秒一次的采样未观察到 DP 或 HDMI 连接器，无法排除极短暂的注册 |

第一次采集的内核环形缓冲区发生覆盖，分析保留了第二次插入时的快照。采集脚本已改成每四秒去重累加。timeleft=0 对应参考代码中等待 USB device_add 的半秒定时器，之后仍然发出了 LINK_CONF，不能把它当成 DP 训练失败。[MAX77705 代码](https://github.com/yanzihan/android_kernel_samsung_sm8475/blob/21993266e002bff3a022c5344f2f79bfed33f79e/drivers/usb/typec/maxim/max77705_usbc.c#L911-L929)

## 原装驱动如何处理 DP

`真机设备树与绑定快照`（仅本地） 显示 qcom,sde-kms 的 connectors 数组有七项，第七项 0x507 对应 qcom,dp_display@ae90000。该设备已绑定 msm-dp-display 平台驱动。平台绑定、DRM 组件匹配和建立可见的 DP 连接器是三个独立步骤。

[离线验证](verify.py) 检查了手机原装 msm_drm.ko 的哈希、只读字符串及 msm_pdev_probe 控制流。函数遍历 connectors，按 15 个字符比较 qcom,dp_display。匹配时进入打印 disabled displayport! 的路径，然后直接读下一个句柄，绕过 component_match_add_release。这一静态判断和[公开代码的 CONFIG_SECDP 条件](https://github.com/yanzihan/android_kernel_samsung_b4q/blob/bbfd76cc69941008b14d6fad932182b96762a932/vendor/qcom/opensource/display-drivers/msm/msm_drv.c#L2017-L2035)一致。没有本次开机早期的执行日志，无法认定这是唯一故障。

## 离线构建

[一键构建](../外接显示驱动构建.command) · `详细报告`（仅本地） · `构建日志`（仅本地） · `校验值`（仅本地）

在这台 Mac 运行脚本即可。依赖 Homebrew LLVM、LLD、GNU Make 和 Python 3，以及本机已留存的 sources 和 private 文件。脚本本身不联网、不调用 ADB。先核验 [475 项输入](build-inputs.lock) 与 [13 个源码对象](files.lock)，再从真机 kheaders.tar.xz 和公开树生成工作副本。原始模块、设备数据和参考源码均留在本地。

- A 组不设置 CONFIG_SEC_DISPLAYPORT，B 组单独打开该选项。[上游配置](https://github.com/yanzihan/android_kernel_samsung_b4q/blob/bbfd76cc69941008b14d6fad932182b96762a932/vendor/qcom/opensource/display-drivers/config/gki_waipiodispconf.h#L10-L22) 据此选择 CONFIG_SECDP。两组都包含 B4 的内屏、小外屏、相同的观测点和兼容修改。A 只模拟原机的 DP 选择，未重建原机全部配置。
- [对象清单](objects.mk) 取自公开 MSM Kbuild 和 Type-C 管理器 Makefile。A 组 149 + 2 个编译单元，B 组 153 + 2 个。显示驱动和 Type-C 管理器分别由 ld.lld -r 部分链接。B 组新增 19 个外部强引用均能在真机导出表找到，其中 manager_notifier_register 来自 usb_typec_manager，dwc3_msm_set_dp_mode_for_ss 来自 dwc3_msm。名称检查不包含 CRC 或参数类型。
- [构建准备](prepare.py) 在工作副本中修正部分日志格式、适配 list_sort 回调，移除只被 #if 0 代码引用的 KGSL 头文件。公开树和 GKI 头文件都缺少对应的 DDR 查询接口，因此用[离线辅助函数](ddr-compat.h)读取真机设备树中存在的 /memory/ddr_device_type。差异记录在 build/dp 下的四份 patch。厂商宏由[本机模块和依赖关系推定](vendor.h)。兼容改动仅适用于此离线实验。
- 参考 [msm-kernel](https://github.com/yanzihan/android_kernel_samsung_sm8475/blob/21993266e002bff3a022c5344f2f79bfed33f79e/Makefile#L1-L6) 为 5.10.274，真机内核为 5.10.198。编译器为 Homebrew Clang 23.1.8，手机使用 Android Clang 12.0.5。未复现完整 Kbuild、LTO、CFI、MODVERSIONS 和模块签名。两组显示代码各有 169 条警告，主要涉及格式字符串。DP、Type-C 管理器、msm_drv 与 sde_kms 文件的编译日志无警告。四个 aggregate.o 都不能加载或刷入。

## 驱动判断

- 实机 usb_typec_manager.ko 导出了 manager_notifier_register，字符串仅出现 usb_host: no support DP 分支。参考源码由 CONFIG_SEC_DISPLAYPORT 选择该分支。[三星 Type-C 管理器](https://github.com/yanzihan/android_kernel_samsung_sm8475/blob/21993266e002bff3a022c5344f2f79bfed33f79e/drivers/usb/typec/manager/usb_typec_manager_notifier.c#L1444-L1457)
- 实机 msm_drm.ko 引用 altmode_register_client 和 fsa4480_switch_event，未找到 manager_notifier_register 导入或 secdp_pdic_noti_cb 符号。三星 SECDP 路径会注册回调处理 LINK_CONF、HPD。现有模块很可能没接上这条通知链。DRM 没有接口还可能有独立的 KMS 枚举、编码器或桥初始化问题。[通知注册](https://github.com/yanzihan/android_kernel_samsung_b4q/blob/bbfd76cc69941008b14d6fad932182b96762a932/vendor/qcom/opensource/display-drivers/msm/dp/dp_display.c#L3944-L3964) · [KMS 枚举](https://github.com/yanzihan/android_kernel_samsung_b4q/blob/bbfd76cc69941008b14d6fad932182b96762a932/vendor/qcom/opensource/display-drivers/msm/sde/sde_kms.c#L2008-L2050)
- 真机设备树的 qcom,dp-aux-switch 指向 disabled 的 fsa4480@42。通用驱动会尝试控制它，但公开的三星分支在对应函数中直接返回成功，不能据此断言电路缺失，也不能盲目启用这个 I²C 节点。[AUX 实现](https://github.com/yanzihan/android_kernel_samsung_b4q/blob/bbfd76cc69941008b14d6fad932182b96762a932/vendor/qcom/opensource/display-drivers/msm/dp/dp_aux.c#L820-L897)
- [q4q 参考配置](https://github.com/FryUpDoe/android_kernel_samsung_q4q/blob/d15f40ece4d3e7c0b3d7c8f64fd977cea19888fd/arch/arm64/configs/q4q_osrc_defconfig#L7410-L7415) 的文件头标为 5.4.86，打开三星选项，关闭通用 TYPEC_DP_ALTMODE。该文件只能辅助理解开关，无法证明 Fold4 量产机的实际走线或配置。公开 b4q 树也和本机版本不同。

## 下一轮实验

1. 在匹配本机 vendor 模块、内核版本和 KMI 的源码上，先以原配置加 [13 处日志补丁](b4q-dp-trace.patch) 做 A 组。补丁路径从 b4q 主工程算起，涉及 msm-kernel 子仓库与 vendor 目录。记录 B4QDP 的 match、probe、bind、kms detected、connector、manager、glink、pdic、aux。内核启动日志需早期留存，插拔脚本只能记录开始以后的事件。
2. B 组增加 [实验配置片段](b4q-dp.config)，核实最终 .config 和外部模块编译选项，再一起构建 Type-C 管理器和 msm_drm 相关依赖。确认 SECDP 的通知注册生效。原始模块不能热替换。此次没有生成、签名或加载任何替代模块。
3. B 组预期看到 match index=6 secdp=1 和 bind rc=0。若缺少对应日志，检查节点顺序、组件探测和主设备绑定。若 kms detected=0，先排查 DP probe 和 KMS 的先后顺序。若有显示器却没建 connector，核对 encoder 和 bridge 初始化返回值。若管理器发出通知却无 pdic 回调，检查编译分支和注册。若回调正常，检查 AUX 读取 DPCD、EDID 的实际结果、链路训练和显示器画面。仅有 HPD、读取长度或合成的 ACK 都不能证明输出正常。
4. 暂时保留内屏启动路线。Android 驱动上的进展不能直接移植到 XNU。未改供电、PHY、GPIO、USB 速度或启动分区。

## 本地复查

- [verify.py](verify.py) 校验 13 个 Git 文件对象、三份手机模块的 SHA-256、两组 Make 和 C 预处理结果、补丁应用与反向恢复，以及原始插拔快照。只需现有 sources/b4q-dp-lab 与 private/external-display，离线复核不会调用 adb。
- [capture.py](capture.py) 可通过 start、status、finish、cleanup 运行一次有时限的观察。start 需要 USB 调试和 Root，程序只向自己的临时目录写入脚本和日志。接回后先 finish 核实 changes 尾行为 done，再 cleanup。原始记录和模块留在本机 private 目录，不要发布。第一次的手机临时目录已清理。
- 预处理、补丁校验、对照编译和部分链接均已通过。尚未在匹配固件的完整内核树里编译或真机验证。公开树的版本与本机不相同，不能把这里的文件当作刷机包。

## 本机刷写前复核

`检查结果`（仅本地） · [源码分支核对](source-check.md) · [本次快照离线复核](../外接显示刷写前复核.command)

本次快照有七个分区和四份文件，保存在本机私有目录。离线复核只校验该次快照和对应的构建产物。命令执行成功仅表示复核完成，输出 HOLD 表示没有可部署的驱动包。不可将原有 boot 恢复包当作 DP 升级包使用。
