# Z Flip4 外接显示源码与接口核对

**结论**　已定位 Android 5.10.198 通用内核、同版本编译器和可用于对照的三星厂商代码。尚未取得 F7210ZCS5FXE5 对应的完整三星构建树。保留手机当前启动与显示环境。

## 去哪里拿

| 资料 | 来源和核对方法 |
|---|---|
| 目标厂商包 | [三星开源站 SM-F7210 查询](https://opensource.samsung.com/uploadSearch?searchValue=SM-F7210)。首先按系统和 vendor 版本 F7210ZCS5FXE5 查询，设备代号 b4q。直接请求得到 403，浏览器两次显示源站 520，无法确认具体可下载的条目。站点恢复后，若列表没有该版本，请用[未发送的英文申请](samsung-source-request.txt)询问三星哪套公开源码覆盖它。 |
| 型号佐证 | [三星系统更新记录](https://doc.samsungmobile.com/SM-F7210/024209220827/zho-cn.html)列有该版本。此手机的启动型号是 SM-F721N，引导版本 F721NKSS3FXE5。SM-F721N 只作交叉核对，不能按其中一个型号直接换整套固件。 |
| Android Common | [5.10.198 Makefile](https://github.com/samsung-sm8475/android_kernel_samsung_sm8475/blob/f40707abde2eb5cd21cf8848f33aefb7e394ad1a/Makefile#L1-L5) 与 [android12-5.10 编译配置](https://github.com/samsung-sm8475/android_kernel_samsung_sm8475/blob/f40707abde2eb5cd21cf8848f33aefb7e394ad1a/build.config.common)。历史提交使用第 9 代 KMI。此归档可用于通用内核对照，不包含当前机型所需的完整三星组件。 |
| Android Clang | [LineageOS 存档](https://github.com/LineageOS/android_prebuilts_clang_kernel_linux-x86_clang-r416183b/tree/54220fd601050b350b2af7adc913089ebf0e7aed) 的 [版本文件](https://github.com/LineageOS/android_prebuilts_clang_kernel_linux-x86_clang-r416183b/blob/54220fd601050b350b2af7adc913089ebf0e7aed/AndroidVersion.txt) 和 [构建清单](https://github.com/LineageOS/android_prebuilts_clang_kernel_linux-x86_clang-r416183b/blob/54220fd601050b350b2af7adc913089ebf0e7aed/manifest_7284624.xml) 与真机 compile.h 的 12.0.5、r416183b、7284624 和 LLVM 提交 c935d99d7cf2016289302412d708641d52d2f7ee 一致。Linux x86-64 工具链尚未运行，本轮检查使用 Mac 本机编译器。 |
| B4Q 厂商代码 | [B4Q 显示驱动](https://github.com/yanzihan/android_kernel_samsung_b4q/tree/bbfd76cc69941008b14d6fad932182b96762a932/vendor/qcom/opensource/display-drivers/msm)、[Type-C 管理器](https://github.com/yanzihan/android_kernel_samsung_sm8475/blob/21993266e002bff3a022c5344f2f79bfed33f79e/drivers/usb/typec/manager/usb_typec_manager_notifier.c) 和 [DWC3 定义](https://github.com/yanzihan/android_kernel_samsung_sm8475/blob/21993266e002bff3a022c5344f2f79bfed33f79e/drivers/usb/dwc3/dwc3-msm-core.c#L5226-L5251)。相应厂商内核为 5.10.274，未证明和 FXE5 的源码相同。 |

`本地下载目录`（仅本地） · [校验清单](source-inputs.sha256) · [公开分支对照](source-check.md)

## 哪些证据已经拿到

1. `原机接口记录`（仅本地）覆盖 B 组 766 个不同的外部强引用。其中 685 个由内核提供，81 个来自厂商模块。内核版本表有 2718 项同时见于原有模块的导入记录，核对未见冲突。没有把这些值写回实验模块。
2. `导出接口对照`（仅本地）使用同版 genksyms 从候选源码重新计算，原机显示驱动 53 项、管理器 7 项都吻合。B 组另外导出 secdp_pdic_reset_cb 和 secdp_wait_for_disconnect_complete。
3. B 组新增的 19 个引用分别检查了提供方源码。其中 `17 项通用内核接口`（仅本地）的定义、Type-C 的 manager_notifier_register 以及 `DWC3 的 dwc3_msm_set_dp_mode_for_ss`（仅本地） 算出的版本均与原机记录一致。仅从`调用方声明`（仅本地）计算曾有 11 项差异，调用方不一定看到完整类型，不能用这种方法代替提供方的构建记录。
4. 所核对的 DWC3 源文件有 16 项同名导出，其中 14 项吻合。dwc3_msm_set_dp_mode 和 dwc3_msm_release_ss_lane 两项不同。B 组未直接引用这两项。保留原机 USB 控制器驱动。公开显示源码中 [dwc3_msm_set_dp_mode_for_ss(false) 的调用点](https://github.com/yanzihan/android_kernel_samsung_b4q/blob/bbfd76cc69941008b14d6fad932182b96762a932/vendor/qcom/opensource/display-drivers/msm/dp/dp_display.c#L3815-L3822) 在断开阶段，无法据此推断高速通道已接通。

## 还缺什么

这次取得了原机记录和部分源码的版本对照。它们不等于由匹配的厂商构建生成的 Module.symvers。运行内核版本为 5.10.198-android12-9-1522771-abF7210ZCS5FXE5，原机模块 vermagic 在第 9 代标记后还带有 gki 字段。应复现实际的 GKI 和 vendor 构建关系，保留真正的 CFI、LTO、版本校验和启动验证。还要确认两块屏幕的配置、恢复路径以及 AUX 和高速物理链路。当前没有可加载的实验模块。

[一键离线复核](../外接显示源码复核.command)需要本机保存的源文件、手机备份和前一轮编译目录。它不访问手机，运行成功只表示核对完成。`刷写前检查`（仅本地）仍为暂停状态。
