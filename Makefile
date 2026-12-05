PYTHON ?= python3
IVERILOG ?= iverilog
VVP ?= vvp
YOSYS ?= yosys
NEXTPNR ?= nextpnr-ecp5
FREQ ?= 50
RTL := rtl/ddc_mixer.sv rtl/halfband_decim.sv rtl/halfband_folded.sv rtl/stream_ddc.sv
RTL_DEPS := rtl/round18.svh rtl/hb_coeff.svh rtl/sine_q15.hex
.PHONY: test compare measure synth synth-reference pnr clean tables
build:
	mkdir -p build
build/tb: $(RTL) $(RTL_DEPS) sim/tb_ddc.sv | build
	$(IVERILOG) -g2012 -Wall -I rtl -s tb_ddc -o $@ $(RTL) sim/tb_ddc.sv
build/tb-reference: $(RTL) $(RTL_DEPS) sim/tb_ddc.sv | build
	$(IVERILOG) -g2012 -Wall -I rtl -s tb_ddc -Ptb_ddc.SHARED=0 -o $@ $(RTL) sim/tb_ddc.sv
build/tb-stage-%: rtl/halfband_folded.sv $(RTL_DEPS) sim/tb_halfband_folded.sv | build
	$(IVERILOG) -g2012 -I rtl -s tb_halfband_folded -Ptb_halfband_folded.FOLD=$* -o $@ rtl/halfband_folded.sv sim/tb_halfband_folded.sv
tables:
	$(PYTHON) scripts/gen_tables.py --check
test: tables build/tb build/tb-stage-2 build/tb-stage-4
	VVP="$(VVP)" $(PYTHON) tests/run.py
	VVP="$(VVP)" $(PYTHON) tests/compare.py edges
compare: test build/tb-reference
	VVP="$(VVP)" $(PYTHON) tests/run.py --tb build/tb-reference --outdir build/reference
	$(PYTHON) tests/compare.py paired
measure: build/tb
	VVP="$(VVP)" $(PYTHON) tests/run.py --measure
synth: | build
	$(YOSYS) -Q -T -q -l build/synthesis.log -p 'read_verilog -sv -Irtl $(RTL); synth_ecp5 -top stream_ddc -json build/ddc.json; check -assert'
	$(PYTHON) scripts/resource.py build/ddc.json build/resources.json
synth-reference: | build
	$(YOSYS) -Q -T -q -l build/synthesis-reference.log -p 'read_verilog -sv -Irtl $(RTL); chparam -set SHARED 0 stream_ddc; synth_ecp5 -top stream_ddc -json build/ddc-reference.json; check -assert'
	$(PYTHON) scripts/resource.py build/ddc-reference.json build/resources-reference.json
pnr: synth
	$(NEXTPNR) --85k --package CABGA381 --speed 6 --freq $(FREQ) --seed 7 --lpf-allow-unconstrained --json build/ddc.json --textcfg build/ddc.config --report build/pnr-timing.json > build/pnr.log 2>&1
	$(PYTHON) scripts/timing.py build/pnr-timing.json build/timing-summary.json
clean:
	rm -rf build
