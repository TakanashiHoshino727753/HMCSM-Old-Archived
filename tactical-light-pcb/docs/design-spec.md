# 设计规格说明

## 1. 系统架构

```text
USB-C (PD 9V/2A) ──► TCPP01-M12 + T1 OVP ──► BQ25798 (2S charger + power path) ──► SYS
                                                        │                         ├──► LM3409 + AOD4185 ──► LED 3 A
                                                        │                         ├──► TPS562201 3.3 V ──► MCU / logic
                                                        │                         └──► TPS562201 5 V ──► laser / aux
                                                        └──► BAT_P ◄──► 2S pack (B+/BM/B-)
                                                                         │
                                                                HY2120 + 8205A low-side protection
```

## 2. 电源与电池

### 2.1 USB-C / PD

| 信号 | MCU 引脚 | 说明 |
|---|---|---|
| CC1 | PA8 (pin 36) | UCPD1_CC1，经 TCPP01 CC1/CC1c |
| CC2 | PB15 (pin 35) | UCPD1_CC2，经 TCPP01 CC2/CC2c |
| DBCC1 | PA9 (pin 37) | 未使用（NC，死电池由 TCPP01 管理） |
| DBCC2 | PA10 (pin 42) | 未使用（NC） |
| TCPP_DB | PB13 (pin 33) | TCPP01 DB/，上电后拉高释放死电池钳位 |
| TCPP_FLT | PB14 (pin 34) | TCPP01 FLT/ 开漏故障输出，10 k 上拉 |
| USB_DM | PA11 (pin 43) | USB_DRD_FS |
| USB_DP | PA12 (pin 44) | USB_DRD_FS |

- USB-C VBUS 引脚 A4/A9/B4/B9 并联为 **VBUS_CONN**；GND A1/A12/B1/B12 并联；S1 接 CHASSIS。
- VBUS_CONN 经 SMBJ12A TVS、100 nF/50 V ESD 电容、1 µF/25 V 后进入 TCPP01-M12 + T1 高边 N-MOS，T1 输出为系统 **VBUS**。
- D+/D− 经 USBLC6-2SC6 做 ESD 保护后进 MCU。
- 无外部晶振：系统时钟 HSI16 → PLL 64 MHz；USB 时钟 HSI48 + CRS（USB SOF 同步）。

### 2.1.1 CC / VBUS OVP 保护（TCPP01-M12）

- U9：TCPP01-M12，QFN-12 3×3 mm（EP 接 GND），3.3 V 供电。
- CC 路径：USB-C A5/B5 → CC1_CONN/CC2_CONN → TCPP01 CC1c/CC2c（pin7/pin9）；TCPP01 CC1/CC2（pin3/pin1）→ MCU PA8/PB15。CC1_CONN/CC2_CONN 各 220 pF 到 GND。
- VBUS 路径：VBUS_CONN → T1 AO3400A 漏极（D）；T1 源极（S）→ 系统 VBUS；T1 栅极（G）→ TCPP01 GATE（pin5）；G–S 100 kΩ 下拉。TCPP01 IN_GD（pin8）→ VBUS_CONN；SOURCE（pin4）→ VBUS。
- VBUS_CTRL（pin6）由 VBUS_CONN 经 10 kΩ/1.15 kΩ 分压设定 OVP 约 12.1 V；超过阈值时 TCPP01 关断 T1 并拉低 FLT/。
- FLT/（pin11）开漏，10 kΩ 上拉到 3.3 V，接 MCU PB14。
- DB/（pin10）接 MCU PB13：上电复位期间为低，TCPP01 提供死电池 Rd 钳位；固件启动并开启 UCPD Rd 后拉高，关闭死电池钳位并闭合 CC OVP 开关。
- PD 状态机：GoodCRC、Source_Capabilities → Request → Accept → PS_RDY、Reject 回退 5 V、Wait、Soft_Reset、硬复位检测；未实现 PPS/VDM，未做 USB-IF 认证。

### 2.2 BQ25798 充电

- I2C 地址：0x6B（8 位 0xD6）。
- PROG：8.2 kΩ 到 GND → 2S、750 kHz。
- 电感：2.2 µH（SRN8040TA），SW1–SW2。
- 输入：系统 VBUS（T1 之后）2×10 µF + 100 nF；PMID 2×10 µF + 100 nF。
- 输出：SYS 4×10 µF + 100 nF；BAT 2×10 µF。
- REGN：4.7 µF；BTST1/2：47 nF；SDRV：1 nF 到 GND；BATP：100 Ω 到 BAT_P。
- TS：REGN–10 k–TS–10 k–GND（固定 25 °C 窗口）；ILIM_HIZ 直接接 REGN。
- VAC1/VAC2 接 VBUS；ACDRV1/2 接 GND。
- CE：MCU PB2，100 k 上拉；INT：PB1；STAT：PB8；QON：PB12。
- 初始化寄存器：REG10=0xA0、REG0A=0x63、REG00=0x0E、REG01/02=840、REG03/04=200、REG05=0x2E、REG06/07=200、REG0F=0xA2。

### 2.3 3.3 V / 5 V 降压

两路 TPS562201DDCR，SOT-23-6，输入 SYS：

| 输出 | 上分压 | 下分压 | 前馈 | 电感 | 输出电容 |
|---|---|---|---|---|---|
| 3.3 V | 100 k | 30.1 k | 22 pF | 4.7 µH | 2×22 µF + 100 nF |
| 5 V | 100 k | 18.2 k | 22 pF | 4.7 µH | 2×22 µF + 100 nF |

### 2.4 2S 保护与均衡

- HY2120-CB：VDD 经 330 Ω 到 BAT_P，VC 经 330 Ω 到 BM，VSS 到 B_NEG；VDD/VC 各 100 nF 到 B_NEG；CS 经 2 kΩ 到 GND。
- 8205A：D1/D2 短接为 PROT_DRAIN；S1 到 B_NEG；S2 到 GND；G1=OD，G2=OC。
- 均衡：Cell 1 Q4 AO3401 + 100 Ω + Q5 2N7002；Cell 2 Q6 AO3401 + 100 Ω + Q7 2N7002；30 mV 启动 / 10 mV 停止。
- 电池采样：BAT_P 与 BM 各经 100 k/33 k 分压，100 nF 滤波，进 PA2/PA1。

## 3. 照明 LED 驱动

- 拓扑：P-FET 降压恒流（LM3409HV + AOD4185）。
- 采样：3×0.1 Ω 1206 并联 = 33.3 mΩ，CSP=SYS，CSN=Q1_SRC。
- IADJ 100 kΩ → VCST=100 mV → ILED=3.0 A；ROFF 100 kΩ，COFF 22 pF；UVLO 100 k/27 k；VCC 1 µF 到 SYS。
- EN：PA0/TIM2_CH1，1 kHz PWM；100 k 下拉默认关。
- 功率级：Q1 AOD4185、D1 SS54、L3 10 µH、C38 2.2 µF。
- NTC：3.3 V–10 k–NTC_SENSE–J1 pin3（外部 10 k NTC）–J1 pin4/GND；PA3 ADC。

## 4. 激光

- J3 3P：pin1 LASER_OUT，pin2 GND，pin3 LASER_EN。
- 供电选择 JP1：1=5 V，2=LASER_VCC，3=3.3 V；默认短接 1–2。
- 高边开关：Q2 AO3401；Q3 2N7002 拉低栅极；100 k 上拉 + 100 k 下拉；PB9 控制，上电默认低。

## 5. 人机接口

- 按键 J6：2.5 mm 单声道插孔，tip=KEY（PB0），sleeve=GND；10 k 上拉 + 100 nF。
- LED：LED1 红 PA4，LED2 黄 PA5，LED3 绿 PA6，LED4 绿 PA7，各 1 k。
- 逻辑：单击灯开/关；双击 10 Hz 爆闪；长按 800 ms 激光开/关；灯与激光可同时亮。
- 电量显示：<6.6 V 红；6.6–7.2 V 黄；7.2–7.8 V 绿1；>7.8 V 绿2；<6.0 V 关断 LED。

## 6. 机械与 PCB

- 尺寸：40 × 62 mm，6 层，1.6 mm，双面贴片。
- 叠层：F.Cu / In1 GND / In2 SYS / In3 BAT_P / In4 GND / B.Cu。
- 铜厚：1 oz（0.035 mm）；建议 3 A 连续工作时选 2 oz。
- 安装孔：4× M2（2.2 mm 孔，4.4 mm 焊盘）接 CHASSIS；CHASSIS 通过 1 MΩ // 1 nF 接 GND。
- 连接器：J1 JST XH 4P；J2 JST XH 3P；J3 JST XH 3P；J5 2×3 2.54 mm SWD；JP2 BOOT0 焊锡跳线。
- 最小规则：间距 0.15 mm，板边 0.05 mm，孔间距 0.2 mm，最小线宽 0.15 mm，过孔 0.45/0.20 mm。
- BQ_BATP 全部 0.25 mm。

## 7. 设计数据统计

- 器件：151 个（含 4 个安装孔）。
- 网络：86 个。
- 原理图 ERC：0 违规。
- PCB DRC：0 违规，0 未连接。
