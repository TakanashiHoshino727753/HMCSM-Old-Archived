# Tactical Light Controller — STM32G0B1 + 6 层 PCB

单键控制 10 W 照明 LED 与 5 mW 520 nm 瞄准激光的手持照明控制器。  
本版本按最新要求改为 **STM32G0B1RBT6**，恢复 USB-C 直连 MCU（移除 CH340N），PCB 升级为 **6 层**，最终实现 **ERC 0 违规、DRC 0 违规、0 未连接飞线**。

## 关键指标

| 项目 | 参数 |
|---|---|
| 主控 | STM32G0B1RBT6，LQFP64，128 KB Flash / 144 KB RAM |
| USB | USB-C 16P，USB 2.0 FS 直连 PA11/PA12，CDC ACM + ROM DFU 跳转 |
| PD | UCPD1（CC1=PA8，CC2=PB15），请求 9 V / 2 A，失败回退 5 V |
| CC/VBUS 保护 | TCPP01-M12 + AO3400A 高边 N-MOS：CC OVP、VBUS OVP（约 12.1 V）、ESD、死电池管理 |
| 充电 | BQ25798，2S 8.4 V / 2 A，I2C 0x6B，电源路径，边充边用 |
| 电池 | 2S 聚合物，3 线 B+/BM/B-，HY2120-CB + 8205A 保护，MCU 100 Ω 均衡 |
| LED | LM3409HV + AOD4185，3 A 恒流，10 µH，3×0.1 Ω 采样，TIM2_CH1 PWM |
| 激光 | 520 nm 5 mW 模组，AO3401 高边开关，默认关，长按开关 |
| 3.3 V / 5 V | 两路 TPS562201，4.7 µH，22 µF 输出 |
| 按键 | 2.5 mm 单声道插孔；单击灯开关、双击 10 Hz 爆闪、长按激光开关 |
| 指示 | 1 红 1 黄 2 绿，电量/告警指示；6.6 V 告警，6.0 V 关断 |
| 热保护 | LED NTC 10 k：75 °C 降功率，90 °C 关断 |
| 板子 | 40 × 62 mm，6 层，1.6 mm，双面贴片 |
| 叠层 | F.Cu / In1 GND / In2 SYS / In3 BAT_P / In4 GND / B.Cu |
| 结果 | ERC 0，DRC 0，未连接 0，飞线 0 |

## 目录结构

```text
tactical-light-pcb/
├── hardware/
│   ├── tactical-light.kicad_pro
│   ├── tactical-light.kicad_sch
│   ├── tactical-light.kicad_pcb
│   ├── tactical.kicad_sym
│   ├── fp-lib-table / sym-lib-table
│   ├── footprints/tactical.pretty/Jack_2.5mm_Mono_THT.kicad_mod
│   └── production/
│       ├── bom.csv
│       ├── gerbers/                 # Gerber + Excellon 钻孔
│       ├── tactical-light-pos.csv   # 贴片坐标
│       ├── tactical-light-preview.pdf
│       ├── tactical-light-schematic.pdf
│       ├── freerouting-final.log
│       ├── drc-final.rpt            # 0 violations
│       ├── erc.rpt                  # 0 violations
│       ├── drill-report.txt
│       └── firmware/                # .bin / .hex
├── firmware/
│   ├── CMakeLists.txt
│   ├── cmake/arm-none-eabi.cmake
│   ├── linker/STM32G0B1RBTx_FLASH.ld
│   ├── Drivers/                     # STM32G0 HAL/LL + CMSIS
│   ├── Middlewares/                 # ST USB Device Library (CDC)
│   └── src/                         # main/app/adc/bq25798/pd_sink/usbd_*
├── scripts/
│   ├── design_data.py               # 器件/网络单一数据源
│   ├── gen_sch.py                   # 原理图 + BOM
│   ├── gen_pcb.py                   # 6 层 PCB 布局 + DSN
│   ├── import_ses.py                # 导入 FreeRouting SES
│   ├── add_zones_only.py / fill_one.py
│   └── fix_routed.py
├── docs/
│   ├── design-spec.md
│   └── test-plan.md
└── hardware/fab-notes.md
```

## 复现流程

### 1. 生成原理图 / BOM

```bash
cd tactical-light-pcb
python3 scripts/gen_sch.py
cd hardware
kicad-cli sch erc -o production/erc.rpt --exit-code-violations tactical-light.kicad_sch
```

### 2. 生成 PCB、自动布线、铺铜

```bash
cd tactical-light-pcb
/usr/bin/python3 scripts/gen_pcb.py
cd hardware/production
freerouting -de tactical-light.dsn -do tactical-light.ses -mp 60 \
  --router.optimizer.enabled=false -mt 2
cd ..
/usr/bin/python3 ../scripts/import_ses.py
/usr/bin/python3 ../scripts/add_zones_only.py
for i in 0 1 2 3 4 5; do /usr/bin/python3 ../scripts/fill_one.py $i; done
kicad-cli pcb drc -o production/drc-final.rpt --exit-code-violations tactical-light.kicad_pcb
```

> 说明：FreeRouting 需要多轮迭代才能在当前 40×62 mm 双面高密度布局下达到 0 未连接；本次最终结果由 60 pass + 多策略回退得到（open-escape 阶段 0 unrouted / 0 violations）。  
> BQ_BATP 已全部改为 0.25 mm；其余信号/电源走线以 0.25 mm 为主，少量 0.15–0.2 mm 短颈缩在板级规则内，SYS/BAT_P 由内层电源平面承担，GND 为 4 层铺铜。

### 3. 导出生产文件

```bash
cd tactical-light-pcb/hardware
kicad-cli pcb export gerbers -o production/gerbers \
  -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts,F.Fab,B.Fab \
  --subtract-soldermask tactical-light.kicad_pcb
kicad-cli pcb export drill -o production/gerbers --format excellon --excellon-units mm \
  --generate-report --report-path production/drill-report.txt tactical-light.kicad_pcb
kicad-cli pcb export pos -o production/tactical-light-pos.csv --format csv --units mm \
  --side both --smd-only tactical-light.kicad_pcb
```

### 4. 编译固件

```bash
cd tactical-light-pcb/firmware
cmake -S . -B build -DCMAKE_TOOLCHAIN_FILE=cmake/arm-none-eabi.cmake -DCMAKE_BUILD_TYPE=Release
cmake --build build -j2
```

产物：

- `firmware/build/tactical-light.elf`
- `firmware/build/tactical-light.bin`
- `firmware/build/tactical-light.hex`

当前构建：`text 65712 / data 2100 / bss 8592`，Flash 67.7 KB（51.7%），RAM 10.7 KB（7.2%）。

## 固件功能

- **USB CDC ACM**：设备枚举为 `0483:5740`，支持文本命令调试。
- **USB-PD Sink**：UCPD1 发送 GoodCRC、解析 Source_Capabilities、请求 9 V / 2 A；若 9 V 不可用或被 Reject 则回退 5 V；支持 Wait、Soft_Reset、硬复位检测；PS_RDY 后通知 BQ25798 调整输入限流。
- **TCPP01 控制**：上电保持 PB13/DB/ 为低，让 TCPP01 提供死电池 Rd；UCPD 初始化后拉高 PB13，关闭死电池钳位并闭合 CC OVP 开关；PB14 读取 FLT/ 故障。
- **充电管理**：BQ25798 初始化 2S 8.4 V / 2 A，VSYSMIN 6.0 V，VINDPM 4.6 V，VAC OVP 12 V，关闭看门狗；CE 由 MCU 控制。
- **按键逻辑**：20 ms 消抖；单击灯开/关；双击 10 Hz 爆闪；长按 800 ms 切换激光；单击/双击/长按互不干扰。
- **LED 驱动**：TIM2_CH1 1 kHz PWM；NTC 75–90 °C 线性降功率；>90 °C 关断；电池 <6.0 V 关断。
- **激光安全**：上电默认关；>90 °C 或电池 <6.0 V 自动关；仅长按或 USB 命令打开。
- **电量与均衡**：ADC 读取总压与中点电压，计算两节电压；100 Ω 泄放均衡，30 mV 启动 / 10 mV 停止，带回差。
- **DFU**：USB 命令 `dfu` 跳转 STM32G0 ROM 系统 Bootloader（0x1FFF0000）；`JP2` 短接也可强制 BOOT0。

### USB CDC 命令

```text
help
status
led on | off | strobe | pwm <0-100>
laser on | off
bal auto | off | 1 | 2
dfu
reset
```

## 重要说明与限制

- **PD 协议栈**：覆盖 GoodCRC、Source_Capabilities → Request → Accept → PS_RDY、Reject 回退、Soft_Reset 和硬复位检测；未实现 PPS/VDM/完整 USB-PD 3.x 状态机，也未做 USB-IF 认证（认证需送实验室测试）。打样验证时建议用 PD 分析仪确认。
- **CC/VBUS 保护**：已加入 TCPP01-M12 + AO3400A 高边 N-MOS，提供 CC OVP、VBUS OVP（约 12.1 V）、CC/VBUS ESD 和死电池管理；固件启动后拉高 PB13/DB/ 释放死电池钳位。BQ25798 VAC OVP 仍设为 12 V。
- **3 A LED 路径**：当前 0.25 mm 走线 + 内层 SYS 平面 + 4 层 GND 铺铜；若需长时间 100% 亮度，建议打样选择 **2 oz 铜厚** 或后续在 LED_SW/LED_PLUS 增加局部铺铜。
- **BQ_BATP**：已全部改为 0.25 mm；少量其他网络存在 0.15–0.2 mm 短颈缩（如 BQ_PROG、CHG_SCL 等），均在 0.15 mm 板级最小线宽规则内。
- **丝印**：为在 40×62 mm 双面高密度布局下保持 0 DRC，器件轮廓已放在 F.Fab/B.Fab，F.SilkS/B.SilkS 基本为空；装配请以坐标文件与 Fab 图为准。需要丝印位号时可在打样前重新打开并调整位置。
- **固件未在实物上验证**：已完成编译与链接，需按 `docs/test-plan.md` 上电验证后再使用。
