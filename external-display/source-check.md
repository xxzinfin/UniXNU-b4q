# Flip4 外接显示实验的厂商内核来源核对

另见[历史提交、编译器和实机接口对照](source-findings.md)。下表仅列出最初核对的分支。

目标为 b4q，Android 与 vendor 版本 F7210ZCS5FXE5，启动版本 F721NKSS3FXE5，运行内核 5.10.198-android12-9-1522771-abF7210ZCS5FXE5。以下检查读取各分支的顶层 Makefile，只记录当次查询的文件对象。分支之后可能发生变化。没有一项能直接证明与本机的模块 ABI 兼容。未查遍历史提交。

| 仓库 | 分支 | 版本 | Makefile Git 对象 |
|---|---|---|---|
| [QXXXZZZZ/android_kernel_samsung_sm8475](https://github.com/QXXXZZZZ/android_kernel_samsung_sm8475/blob/main/Makefile) | main | 5.10.226 | e0a9f58cdb360f245e52fc7111a0a53dba92137d |
| [cat658011/android_kernel_samsung_sm8475](https://github.com/cat658011/android_kernel_samsung_sm8475/blob/Something-15/Makefile) | Something-15 | 5.10.226 | 8e3bf3bc4210074beb592ce30dfc6272b014e889 |
| [rainbowdashh/android_kernel_samsung_SM8475_b4q](https://github.com/rainbowdashh/android_kernel_samsung_SM8475_b4q/blob/msm-kernel/Makefile) | msm-kernel | 5.10.168 | 23707f6cf995216d67313656c9839eb80d8c773e |
| [rainbowdashh/android_kernel_samsung_SM8475_b4q](https://github.com/rainbowdashh/android_kernel_samsung_SM8475_b4q/blob/twrp-12.1/Makefile) | twrp-12.1 | 5.10.168 | e1ac6a432ad5daddf4ae75f1403bcd4b16035ca6 |
| [samsung-sm8475/android_kernel_samsung_sm8475](https://github.com/samsung-sm8475/android_kernel_samsung_sm8475/blob/KERNEL.PLATFORM.1.0.r1-18500-kernel.0/Makefile) | KERNEL.PLATFORM.1.0.r1-18500-kernel.0 | 5.10.226 | 8e3bf3bc4210074beb592ce30dfc6272b014e889 |
| [xfwdrev/android_kernel_samsung_sm8475](https://github.com/xfwdrev/android_kernel_samsung_sm8475/blob/ASB-2025-05-05_12-5.10/Makefile) | ASB-2025-05-05_12-5.10 | 5.10.236 | 3ca7e9f57bdd56289fe04dff3e4f26cf59c9ff0b |
| [xfwdrev/android_kernel_samsung_sm8475](https://github.com/xfwdrev/android_kernel_samsung_sm8475/blob/KERNEL.PLATFORM.1.0.r1-19100-kernel.0/Makefile) | KERNEL.PLATFORM.1.0.r1-19100-kernel.0 | 5.10.236 | a8ceff6089037639cea527ef66dd1edde92b253c |
| [xfwdrev/android_kernel_samsung_sm8475](https://github.com/xfwdrev/android_kernel_samsung_sm8475/blob/android12-5.10.236_r00/Makefile) | android12-5.10.236_r00 | 5.10.236 | 3ca7e9f57bdd56289fe04dff3e4f26cf59c9ff0b |
| [xfwdrev/android_kernel_samsung_sm8475](https://github.com/xfwdrev/android_kernel_samsung_sm8475/blob/msm-kernel/Makefile) | msm-kernel | 5.10.269 | 7f77a7462ef50226edfbf8f8dd4cb6544c4aeebb |
| [xfwdrev/android_kernel_samsung_sm8475](https://github.com/xfwdrev/android_kernel_samsung_sm8475/blob/samsung-merged/Makefile) | samsung-merged | 5.10.236 | 9511fa046b0244bb5175cdc0f9e88673d1f350e4 |
| [yanzihan/android_kernel_samsung_sm8475](https://github.com/yanzihan/android_kernel_samsung_sm8475/blob/msm-kernel/Makefile) | msm-kernel | 5.10.274 | f93365560fff205f8c747d8bb6f1e8c934fc67c1 |

三星开源站当前请求返回 HTTP 403，未能核实准确的厂商源码包。若取得源码需核对实际 B4Q 配置、编译工具链、Module.symvers 与 KMI。仅有系统固件号或相近的版本号不够。参考 [Android KMI 校验](https://source.android.com/docs/core/architecture/kernel/abi-monitor) 和 [Android 模块存放位置](https://source.android.com/docs/core/architecture/partitions/vendor-odm-dlkm-partition)。
