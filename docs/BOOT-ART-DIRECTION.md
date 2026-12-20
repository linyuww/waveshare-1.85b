# 开机界面与圆屏风格

## 具体图案

本轮开机界面采用 **Blueprint Orbit** 图案。它把 CSS 背景常见的几层规则组合成一张静态 360×360 贴图：

- 18px 间距的青色点阵
- 36px 间距的蓝色斜向细线
- 三段青色、紫色和蓝色扫描弧
- 四个外部节点与中心的低透明度连线
- 深蓝径向渐变底色

这套图案对应 CSS 中常见的 `radial-gradient`、`repeating-linear-gradient` 和圆弧叠层思路。固件只加载生成后的 RGB565 贴图，动态部分只保留一个 LVGL 进度弧，避免开机阶段持续进行大面积计算。

预览文件为 `.cache/ui-preview/boot-screen-preview.png`，资源源文件为 `firmware/main/dark/boot_pattern.c`，生成入口为 `scripts/generate_icons.py`。

## 开机层级

1. 静态 Blueprint Orbit 背景
2. 238px 扫描环，使用青色进度弧和深蓝底弧
3. `WAVE` 品牌字
4. `ORBITAL SYSTEM` 模式标识
5. 启动状态和硬件规格短标签

启动动画持续约 1.05 秒，桌面初始化仍由原有 Brookesia 定时器控制。启动画面结束时，贴图和动画对象随旧 screen 一起释放。

## 主界面风格板

`scripts/preview_main_styles.py` 会生成四种 360×360 圆屏方案，并合成 `.cache/ui-preview/main-style-board.png`。

| 风格 | 视觉特征 | 适用方向 |
| --- | --- | --- |
| Orbital | 深蓝渐变、同心轨道、少量光点 | 当前默认桌面，最稳妥 |
| Blueprint | 点阵、斜线、技术扫描弧 | 与开机界面统一 |
| Prism Glass | 紫色斜向玻璃条、半透明卡片 | 更强的科技感 |
| Aurora Mesh | 青蓝与紫色柔和光晕、细环 | 更柔和的高级感 |

桌面静态资源继续由 C/Python 生成，状态文字、点击反馈和进度弧由 LVGL 动态渲染。这样替换美术风格时，不需要修改 BLE、Wi‑Fi 或应用服务代码。

## 参考来源

Design.com 提供的是 AI 设计和品牌模板工具，本身没有可直接复用的 CSS 图案代码。本轮采用其“设计方向先确定，再输出静态资源”的工作方式，并使用公开的纯 CSS pattern generator 作为技术图案参考。具体参考包括 [Design.com](https://www.design.com/)、[CSS Pattern Generator](https://codeshack.io/css-pattern-generator/) 和 [MagicPattern CSS Backgrounds](https://www.magicpattern.design/tools/css-backgrounds)。
