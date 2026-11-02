PDK_ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
KLAYOUT ?= klayout
MAGIC ?= magic
NETGEN ?= netgen
GDS ?= layout.gds
NETLIST ?= layout.spice
TOP ?= TOP
OUT ?= build
CIRCUIT ?=
CIRCUIT_TOP ?= $(TOP)

.PHONY: all drc ant lvs lvl netgen-lvs verify-devices magic-drc magic-lvs magic-pex mpw-assemble clean

all: drc ant lvs

$(OUT):
	mkdir -p $(OUT)

drc: | $(OUT)
	$(KLAYOUT) -b -r libs.tech/klayout/etri_05um_converted_final.drc \
	  -rd gdsfile=$(GDS) -rd topcell=$(TOP) -rd resultsfile=$(OUT)/drc.lyrdb

ant: | $(OUT)
	$(KLAYOUT) -b -r libs.tech/klayout/etri_05um_ant.drc \
	  -rd gdsfile=$(GDS) -rd topcell=$(TOP) -rd resultsfile=$(OUT)/ant.lyrdb

lvs: | $(OUT)
	$(KLAYOUT) -b -r libs.tech/klayout/etri_05um.lvs \
	  -rd gdsfile=$(GDS) -rd topcell=$(TOP) -rd reportfile=$(OUT)/lvs.lyrdb \
	  -rd netlistfile=$(OUT)/$(TOP).spice $(if $(CIRCUIT),-rd circuit="$(CIRCUIT)",)

lvl: | $(OUT)
	python3 libs.tech/klayout/etri_05um_lvl.py --ref $(REF) --test $(GDS) --top $(TOP)

netgen-lvs: | $(OUT)
	python3 tools/verify_netgen.py \
	  --layout "$(abspath $(NETLIST))" --layout-top "$(TOP)" \
	  $(if $(CIRCUIT),--schematic "$(abspath $(CIRCUIT))",) \
	  --schematic-top "$(CIRCUIT_TOP)" --output-dir "$(OUT)/netgen-lvs" \
	  --netgen "$(NETGEN)"

verify-devices: | $(OUT)
	python3 tools/verify_device_extraction.py --output-dir "$(OUT)/devices/klayout" --klayout "$(KLAYOUT)"
	python3 tools/verify_magic_extraction.py --output-dir "$(OUT)/devices/magic" --magic "$(MAGIC)" --netgen "$(NETGEN)"

magic-drc: | $(OUT)
	printf 'tech load $(PDK_ROOT)/libs.tech/magic/SCN3ME_SUBM.10.ETRI.tech -noprompt\ncif istyle "lambda=0.10(ETRI)"\ngds read $(abspath $(GDS))\n::magic::load $(TOP)\ndrc check\ndrc catchup\ndrc count total\nquit\n' | $(MAGIC) -dnull -noconsole

magic-lvs: | $(OUT)
	python3 tools/verify_magic_extraction.py \
	  --gdsfile "$(abspath $(GDS))" --topcell "$(TOP)" \
	  --output-dir "$(OUT)/magic-lvs" --magic "$(MAGIC)" \
	  --netgen "$(NETGEN)" \
	  $(if $(CIRCUIT),--circuit "$(abspath $(CIRCUIT))" --circuit-top "$(CIRCUIT_TOP)",)

magic-pex: | $(OUT)
	libs.tech/magic/run_pex.sh $(GDS) $(TOP) $(OUT)

mpw-assemble:
	python3 tools/assemble_mpw.py --output $(GDS) --top $(TOP) --core CORE=$(CORE_GDS):$(CORE_X):$(CORE_Y):$(CORE_ROT) $(if $(FRAME_GDS),--frame $(FRAME_GDS),) $(if $(PAD_GDS),--pad $(PAD_GDS),) $(if $(CHECK),--check,) $(if $(FORCE),--force,)

clean:
	rm -rf $(OUT)
