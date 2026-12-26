# 打样与装配说明

## 板子参数

- 尺寸：40 × 62 mm
- 接口朝向：J1（LED）/J2（电池）在上边，USB-C 在左边；J6（按键）在左边（USB-C 上方），J3（激光）/J5（SWD）在右边
- 层数：6 层
- 板厚：1.6 mm
- 铜厚：1 oz（建议 2 oz，尤其 LED 3 A 连续工作）
- 材料：FR-4，TG 150+
- 表面处理：HASL 无铅（或沉金，QFN/细间距更易焊）
- 最小线宽：0.15 mm；常规 0.25 mm（BQ_BATP 已全部 0.25 mm）
- 最小间距：0.15 mm
- 最小过孔：0.45 mm 焊盘 / 0.20 mm 钻孔
- 板边间距：0.05 mm
- 孔到孔：0.20 mm

## 叠层

| 层 | 名称 | 用途 |
|---|---|---|
| L1 | F.Cu | 顶层信号 + GND 铺铜 |
| L2 | In1.Cu | GND 平面 |
| L3 | In2.Cu | SYS 电源平面 |
| L4 | In3.Cu | BAT_P 电源平面 |
| L5 | In4.Cu | GND 平面 |
| L6 | B.Cu | 底层信号 + GND 铺铜 |

介质：FR-4，芯板/半固化片各约 0.274 mm，εr≈4.5。总铜厚 6×0.035 mm，阻焊 2×0.01 mm，总厚约 1.6 mm。

## Gerber / 钻孔文件

`production/gerbers/`：F.Cu、In1.Cu、In2.Cu、In3.Cu、In4.Cu、B.Cu、F/B Paste、F/B Mask、F/B Silkscreen、Edge.Cuts、F/B Fab、`tactical-light.drl`。

另有：`tactical-light-pos.csv`、`bom.csv`、`drill-report.txt`、`drc-final.rpt`、`erc.rpt`、`tactical-light-preview.pdf`、`tactical-light-schematic.pdf`。

## 装配注意

1. **双面贴片**：大部分阻容在底层，IC/连接器/功率器件在顶层；按 `tactical-light-pos.csv` 贴装。
2. **USB-C**：HRO TYPE-C-31-M-12，开口朝板边；S1 屏蔽脚接 CHASSIS，不是 GND。
3. **TCPP01-M12 / T1**：U9 为 QFN-12 3×3 mm（EP 接 GND），T1 为 AO3400A SOT-23；T1 漏极接 VBUS_CONN（USB-C 侧），源极接系统 VBUS，栅极接 TCPP01 GATE。注意 U9 pin1 方向与底部 EP 焊接。
4. **BQ25798**：QFN-29，0.4 mm 间距，底部无 EP；注意 pin1 方向，回流焊后检查连锡。
5. **LM3409**：MSOP-10 带 EP，EP 接 GND，需足够过孔/焊膏。
6. **AOD4185 / SS54 / L3**：大电流功率器件，焊盘需饱满；L3 为 12×12 mm 电感。
7. **J1/J2/J3**：JST XH 2.50 mm 立式；J1 4P（LED+/LED−/NTC/NTC_GND），J2 3P（B+/BM/B−），J3 3P（VCC/GND/EN）。
8. **J6**：2.5 mm 单声道插孔，自定义封装；装配前确认实物引脚间距与封装一致（5.0 mm 间距、1.2 mm 钻孔）。
9. **安装孔**：4× M2（2.2 mm 孔，4.4 mm 焊盘），接 CHASSIS；金属外壳通过 1 MΩ // 1 nF 与 GND 隔离。
10. **JP1**：激光供电选择，默认短接 1–2（5 V）；JP2：BOOT0，默认开路。
11. **丝印**：为保持 0 DRC，器件位号/轮廓放在 Fab 层；如需丝印位号，请在打样前打开并重新检查 DRC。
12. **清洗**：免清洗焊膏即可；若清洗，避免超声波清洗 MEMS/晶振类器件（本板无晶振）。

## 关键网络与电流

- SYS：BQ25798 → 3.3 V/5 V buck、LM3409，内层 In2 整层铺铜。
- BAT_P：电池 → BQ25798，内层 In3 整层铺铜。
- GND：F.Cu / In1 / In4 / B.Cu 四层铺铜。
- LED_SW / LED_PLUS：顶层 0.25 mm 走线 + 器件焊盘；3 A 连续工作建议 2 oz 铜厚或后续增加局部铺铜。
- 3.3 V / 5 V：0.25 mm 走线，负载电流较小（MCU/逻辑/激光）。

## 版本

- 硬件版本：2.1（STM32G0B1RBT6、USB-C 直连、6 层、TCPP01-M12 OVP）
- 日期：2026-12-26
- 工具：KiCad 9.0.9、FreeRouting 2.6.0、arm-none-eabi-gcc 13.2.1
- 状态：ERC 0、DRC 0、未连接 0；BQ_BATP 全部 0.25 mm
