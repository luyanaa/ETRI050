#!/usr/bin/env bash
# Magic RC PEX runner for the ETRI 0.5um PDK.
#
# Usage:
#   ./run_pex.sh <layout.gds> <cell> [outdir]
#
# Output:
#   <outdir>/<cell>.spice        extracted netlist with coupling/area caps
#   <outdir>/<cell>.ext          Magic intermediate extraction
#
# Notes:
#   - Magic's full distributed-resistance PEX is the `extresist` command.
#     In batch mode some Magic builds require an interactive window for
#     `extresist`; the script therefore enables capacitance/coupling PEX,
#     which is fully batchable, and leaves the resistance step optional.
#   - To add distributed R interactively:
#       magic -T SCN3ME_SUBM.10.ETRI.tech
#       :::magic::load cell
#       extract all
#       extract do resistance
#       extresist all
#       ext2spice lvs
#       ext2spice cthresh 0
#       ext2spice extresist on
#       ext2spice
set -euo pipefail

if [[ $# -lt 2 ]]; then
  echo "usage: $0 <layout.gds> <cell> [outdir]" >&2
  exit 2
fi

gds=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
cell=$2
outdir=${3:-$(pwd)}
mkdir -p "$outdir"
outdir=$(cd "$outdir" && pwd)

techdir=$(cd "$(dirname "$0")" && pwd)
tech="$techdir/SCN3ME_SUBM.10.ETRI.tech"
cmd=$(mktemp)
trap 'rm -f "$cmd"' EXIT

cat > "$cmd" <<MAGIC
tech load $tech -noprompt
cif istyle "lambda=0.10(ETRI)"
gds read $gds
::magic::load $cell
extract all
extract do capacitance
extract do coupling
ext2spice lvs
ext2spice cthresh 0
ext2spice
quit
MAGIC

cd "$outdir"
magic -dnull -noconsole < "$cmd"
echo "wrote $outdir/$cell.spice"
