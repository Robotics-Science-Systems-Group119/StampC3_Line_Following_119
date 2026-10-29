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

**① 模板里其实已经自带这张图，但放错了位置。**

`DigitalTwin/surface.png` 和 `testsheet_1` 是同一张（420×297，矩形边框 + 量角器）。
问题在于它在 **sketch 根目录**，而 `loadImage("surface.png")` 按 Processing 的惯例找的是 `data/`。
找不到就走 `Simulator.pde:401` 的 fallback，程序化生成一张 **420×297 的圆环**
（半径 125 mm、线宽 19 mm）—— 那是圆的，不是矩形。

**已放好 `DigitalTwin/data/surface.png`（420×297，由 `testsheet_1.svg` 渲染而来）**，两条路都能走通。

**② 上游的 `surface2.png` 是 420×297**，与 `DigitalTwin/surface2.png` 逐字节相同，没有重复收录；
而且代码里**没有任何地方引用 `surface2.png`**，是死文件。
无扩展名的 `robot_position_tool` 与 `.svg` 内容相同，也只留了 `.svg`。
