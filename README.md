# StreamDDC v1.1 · FPGA 定点数字下变频

一个 SystemVerilog 流式数字下变频内核。用 32 位 NCO 将 16 位复数 IQ 搬移到基带，再通过两级 31 抽头半带 FIR 完成 **4 倍降采样**。输入与输出均使用 valid/ready 握手，可承受下游暂停。

v1.1 将两级半带滤波的抽头乘法分别按 2 拍和 4 拍复用。相较 v1.0，DSP 乘法器从 36 个降到 16 个，无反压时的稳态吞吐不变。保留全并行 RTL 作为可复现对照。

[离线验证报告](evidence/report.html) · [设计与时序](docs/DESIGN.md) · [证据摘要](docs/RESULTS.md) · [频谱数据](evidence/spectrum.csv)

[![StreamDDC 验证报告预览](evidence/preview.webp)](evidence/report.html)

## 快速复现

在项目根目录运行。Python 参考模型仅用标准库。

```sh
make compare    # Icarus：两套 RTL 和 Python 对照、复位、长暂停、位宽边界
make measure    # RTL 单音扫频和双音干扰实验
make synth      # Yosys 映射到 ECP5 并输出资源
make synth-reference  # 合成保留的全并行版
make pnr        # nextpnr-ecp5 布局布线，50 MHz 时序约束
```

离线报告打开 `evidence/report.html` 即可；重生成命令为 `python3 docs/report.py evidence build/report.html`。默认综合目标无特定开发板管脚约束，不生成可直接烧写的板级镜像。Windows 可在 WSL 使用同一流程。

## 验证要点

- 10 组功能验收的 6,853 个复数输出，在时分版、全并行版和独立定点模型三者间完全一致。连续输入每拍接受一个复样本、每四拍输出一个；无暂停时首输入握手到首输出为 20 拍（全并行参考 12 拍）。
- 指定双音中，保留音增益约 −0.002 dB，指定带外干扰比保留音低约 84.6 dB。
- FPGA 证据为 ECP5 的工具综合与布局布线，v1.1 布线后内部 Fmax 估计为 67.03 MHz，通过 50 MHz 约束。尚未连接实物板和 ADC。
