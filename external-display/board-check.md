# Flip4 和 Fold4 的 USB-C 走线核查

**暂不建议为原生视频输出刷机。** 已有资料指向 Flip4 缺少完整的 DisplayPort 通路。尾插板上有 SBU 走线的证据，仍然缺四对高速线穿过尾板、排线和主板的逐针证据。还不能把断点定在某一块板上。

`离线图册`（仅本地） · `Flip4 尾板标线原图`（仅本地） · `三星 Flip4 手册`（仅本地） · `三星 Fold4 手册`（仅本地） · `设备树结果`（仅本地）

## 三种证据分别能说明什么

1. **尾插板。** [Borneo 的 SM-F721 更新](https://www.borneoschematics.com/2025/09/daily-borneo-schematics-tecno-camon-19.html)中，文件名以 WA0061.jpg 结尾的 SUB BOARD (ORI) 图标出 VBUS、MUIC_D_P/N、CC1/2 和 SBU1_OUT_CON、SBU2_OUT_CON，未标 TX1、RX1、TX2、RX2。该图选画的网络有限。缺少标线不能当成 NC。它也不能证明 SBU 一直通到主板 AUX 开关。
2. **整机框图。** [Flip4 第 57 页](https://downloadcenter.samsung.com/content/EU/202211/20221118134836728/SM-F721B_RepairGuide_Open_Fre_Rev.1.0_221118.pdf#page=57)画 Type-C 经 OVP LS 到 AP 和 IF PMIC。[Fold4 第 59 页](https://downloadcenter.samsung.com/content/EU/202210/20221020105728091/SM-F936B_RepairGuide_Open_Fre_Rev.1.0_221012b.pdf#page=59)另画 AUX SW. 和一条从 USB TYPE-C Conn. 直达 AP 的线。两张框图详细程度不同，箭头未给出逐对网名。
3. **软件配置和实测。** `22 个设备树条目`（仅本地）中，Fold4 的 12 个条目都定义了 AUX 使能、方向选择、插头方向和 AUX 上拉供电，Flip4 的 10 个条目均无这些 DP 定义。`各自板号 10 的对照`（仅本地）显示，Flip4 真机 USB 控制器使用 high-speed 和占位 PHY，Fold4 离线合并树使用 super-speed 和真实 QMP PHY。两者的 DP 控制器都引用真实 QMP PHY。USB 速度限制本身不足以判定 DP 布线。[Fold4 镜像](https://github.com/samsung-sm8475-dev/android_device_samsung_q4q-twrp/tree/837fd66ee928e78071dce482aa89eff755016db2/prebuilt)来自社区。切勿直接套用另一机型的 GPIO。

[本机第二次插入](README.md#真机证据)收到了 Pin C、Configure ACK 和 HPD 高电平，控制协商成功。没有观察到有效的 DPCD、EDID、链路训练和画面。原装显示驱动还会跳过 DP 组件，所以无画面本身也不能证明物理断线。

## 核对图号和板版

| 项目 | Flip4 | Fold4 |
| --- | --- | --- |
| 参考板型 | SM-F721B/BE | SM-F936B |
| 三星手册第 26 页的 QIF01 | [GH96-15289A 实物](https://shop.headlane.co.uk/web/image/product.template/26618/image_1024?unique=64aa277) | [GH96-15388A 实物](https://shop.headlane.co.uk/web/image/product.template/26636/image_1024?unique=64aa277) |
| 排线 | 第 40–41 页有 UB、FRC 和掀起尾板后才看到的 CTC FPCB | 第 43 页为 USB PBA。第 26 页充电口排线 QME02 是 GH96-15258A |
| 主板点位 | [F721B 预览](https://dominikcell.com/imagenes/samsung-flip-series-z-flip4-f721b-z-flip4-f721b-boardview-pcb-2acfceb0.png) | [F936 预览出处](https://www.borneoschematics.com/2025/01/borneo-schematics-update-samsung-galaxy_12.html) |
| 原理图目录 | [05 AP 接口、10 C2C](https://dominikcell.com/imagenes/samsung-serie-z-z-flip4-sm-f721u-sm-f721b-qcom-common-service-schematic-full-pdf-7d5f6350.png) | [04 USB CONN、05 AP、10 上下 C2C](https://dominikcell.com/imagenes/samsung-serie-z-z-fold4-5g-sm-f936-sm-f936b-qcom-common-service-schematic-full-p-835ea9e1.png) |

本机引导版本指向 F721N，vendor 固件为 F7210。实板尾插料号尚未核实。BoarDray 的 [Flip4](https://www.boardray.com/en/schematics/samsung/galaxy-z-flip4) 和 [Fold4](https://www.boardray.com/en/schematics/samsung/galaxy-z-fold4) 目录列出 N 和 0 版资料，未取得完整铜层或逐针图，尚不清楚是否含独立 IF SUB 和 CTC 排线。不要把主板堆叠中的 SUB PCB 当成带 USB-C 母座的 IF SUB。

## 最快的实物检查

先核对实板版本。优先找同版备用尾板，由维修人员在离板断电状态下从 USB-C 母座逐段追踪至板间连接器，再核对 CTC 排线和主板。测量遇到串联电容、开关时应按元件分段，单次蜂鸣器无声不能判定断路。

| 母座信号 | 引脚 | 当前证据 |
| --- | --- | --- |
| TX1 ±、RX1 ± | A2/A3、B11/B10 | 去向未确认 |
| TX2 ±、RX2 ± | B2/B3、A11/A10 | 去向未确认 |
| SBU1、SBU2 | A8、B8 | 尾板图有标线，未追到主板 AUX |
| CC1、CC2 | A5、B5 | 有控制协商记录 |

[USB-IF 表 3-4](https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019.pdf#page=68)定义母座引脚。[TI 的 DP 通道说明](https://www.ti.com/document-viewer/lit/html/SSZT765/GUID-E2A58524-B9DF-4C85-8572-E26B66671E97)区分高速主链路与 SBU 上的 AUX。[Pin C 需要四条 DP 通道](https://www.ti.com/lit/eb/slyy228/slyy228.pdf#page=33)。如果只有部分高速对可用，需要另查两通道模式的方向和映射。若四对在尾板都明确悬空，单靠刷内核无法在原尾板上建立原生 DP 主链路。
