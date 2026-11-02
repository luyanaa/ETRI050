#!/usr/bin/env bash
# Fresh research-only characterization. Run inside LibreLane's nix-shell.
set -euo pipefail
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
if [[ ${1:-} == --help ]]; then
    printf 'Usage: %s [new-evidence-directory]\nRun delay, input-capacitance and sequential sweeps, then emit/audit research Liberty.\n' "$0"
    exit 0
fi
if (( $# > 1 )); then
    printf 'Usage: %s [new-evidence-directory]\n' "$0" >&2
    exit 2
fi
CHAR=${1:-"$ROOT/audit/char_$(date +%Y%m%d_%H%M%S)"}
JOBS=${JOBS:-4}
LIB="$ROOT/libs.ref/ETRI050_gen_sc_9t"
mkdir -p -- "$(dirname -- "$CHAR")"
# Refuse reuse: old waveforms and points must never survive a topology change.
mkdir -- "$CHAR"
for mode in delay cin seq; do
    python3 "$ROOT/tools/char_spice.py" --mode "$mode" --jobs "$JOBS" --output "$CHAR"
done
python3 "$ROOT/tools/char_liberty.py" --input "$CHAR/characterization.json" \
    --output "$LIB/lib/ETRI050_gen_sc_9t_9t_research.lib"
python3 "$ROOT/tools/audit_liberty.py" \
    --liberty "$LIB/lib/ETRI050_gen_sc_9t_9t_research.lib" \
    --lef "$LIB/lef/ETRI050_gen_sc_9t.lef"
# Exercise the actual consumer parser, not just the structural table audit.
printf 'read_liberty {%s}\nset cells [get_lib_cells *]\nif {[llength $cells] == 0} { error "Research library has no cells" }\nputs "RESEARCH_LIB_CELLS [llength $cells]"\nexit\n' \
    "$LIB/lib/ETRI050_gen_sc_9t_9t_research.lib" > "$CHAR/read_liberty.tcl"
openroad -no_init -exit -threads 1 "$CHAR/read_liberty.tcl" | tee "$CHAR/liberty_parser.log"
