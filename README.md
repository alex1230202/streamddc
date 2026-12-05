# StreamDDC v1.1 · FPGA 定点数字下变频

SystemVerilog 流式内核：用 32 位 NCO 将 16 位复数 I/Q 搬移到基带，经两级 31 抽头半带 FIR 完成 4 倍降采样。输入和输出均用 valid/ready 握手，支持下游暂停。

[验证报告](evidence/report.html) · [设计与时序](docs/DESIGN.md) · [实验结果](docs/RESULTS.md)

[![StreamDDC 验证报告预览](evidence/preview.webp)](evidence/report.html)

## 验证结果

- **资源与吞吐：**两级抽头乘法按 2 拍和 4 拍复用；ECP5 DSP 乘法器从 36 降至 16。无反压时仍每拍收一个复样本、每四拍出一个，首输出延迟由 12 增至 20 拍。
- **定点对拍：**10 组测试中，时分 RTL、全并行 RTL 和独立 Python 模型的 6,853 个复数输出逐点一致。
- **频谱与时序：**指定双音试验中，输出带外干扰比保留音低约 84.6 dB；ECP5 布线后内部 Fmax 估计 67.03 MHz，通过 50 MHz 约束。未在实物板和 ADC 上验证。

## 复现

需要 GNU Make、Python 3 与 Icarus Verilog；综合和布线另需 Yosys、nextpnr-ecp5。

```sh
make compare
make measure
make synth synth-reference
make pnr
```
