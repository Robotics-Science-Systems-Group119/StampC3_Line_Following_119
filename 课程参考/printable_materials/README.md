# 课程提供的 A3 可打印素材

来源：<https://github.com/semtm0043-42/semtm0043-42.github.io/tree/main/printable_materials>
取回日期：2026-10-29

| 文件 | 用途 |
|---|---|
| `testsheet_1.svg` / `.pdf` | **循迹轨迹**：A3 上一个 302×201 mm 的粗黑矩形边框，**线宽 18.49 mm**。初始 `runLineFollower()` 就是绕这条边框跑。中间那个量角器圆盘（度 + 弧度）是转向标定用的 |
| `testsheet_2.svg` / `.pdf` | 表面传感器标定图：24→16 mm 圆点、逐级变窄的黑条、100%→0% 灰块、4→14 mm 点阵、连续灰阶条、四种纹理 |
| `testsheets_2pages.pdf` | 上面两张合订，一次打印 |
| `robot_position_tool.svg` | A4 起跑定位治具，剪掉虚线圆，车卡进去摆位 |

## 打印

**100% / 实际大小**，不要选"适应页面"。三个 PDF 实测 MediaBox 都是 `1191×842 pt = 420×297 mm`，精确 A3 横向。

## 导出给仿真

`DigitalTwin` 读的是 `DigitalTwin/data/surface.png`，**1 像素 = 1 毫米**，所以 A3 要导出成 **420 × 297 px**。

- Inkscape → File → Export → 选 Page、PNG、**DPI 手动设 25.4**
- 导出后核对像素尺寸必须是 `420 × 297`

⚠️ `testsheet_2.svg` 里 Inkscape 记着 `export-xdpi="96"`，照搬会得到 1587×1123。

## 两个要留意的

**① `DigitalTwin/` 下现在没有 `data/` 目录。**

不放 `surface.png` 的话，`Simulator.pde:401` 会走 fallback，程序化生成一张 **420×297 的圆环**
（半径 125 mm、线宽 19 mm）—— **那是圆，不是矩形**。真机绕矩形跑、仿真绕圆跑，两边的路径根本不是一回事，
后面的对比就失去意义了。

**② 上游还发了 `surface2.png`（164×41 px）**，与 `DigitalTwin/surface2.png` 逐字节相同，没有重复收录。
无扩展名的 `robot_position_tool` 与 `.svg` 内容相同，也只留了 `.svg`。
