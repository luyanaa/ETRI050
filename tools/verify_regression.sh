#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
out=${1:-"$root/build/regression"}
mkdir -p "$out"
out=$(CDPATH= cd -- "$out" && pwd)

model="$root/libs.tech/models/05cmos_model_260210.lib"
model_flat="$out/05cmos_model_mos.lib"
awk '
    toupper($1) == ".LIB" {
        section = toupper($2)
        gsub(/\r/, "", section)
        in_mos = (section == "MOS")
        next
    }
    toupper($1) == ".ENDL" { in_mos = 0; next }
    in_mos {
        line = $0
        if (toupper($1) == ".MODEL") seen_tpb = 0
        if (toupper(line) ~ /TPB[[:space:]]*=/) {
            if (seen_tpb) {
                sub(/[[:space:]]TPB[[:space:]]*=[[:space:]]*[^[:space:]]+/, "", line)
            } else {
                seen_tpb = 1
            }
        }
        print line
    }
' "$model" >"$model_flat"
cat >"$out/model_smoke.cir" <<EOF
ETRI050 one-device operating-point smoke
.include "$model_flat"
VDS d 0 DC 1.0
VGS g 0 DC 2.0
VSS s 0 DC 0
VBS b 0 DC 0
M1 d g s b nmos4 W=6u L=0.5u
.OP
.END
EOF

ngspice_status=NOT_AVAILABLE
if command -v ngspice >/dev/null 2>&1; then
    if (CDPATH= cd -- "$out" && ngspice -b -o "$out/ngspice.log" "$out/model_smoke.cir") \
        && grep -q "No. of Data Rows" "$out/ngspice.log"; then
        ngspice_status=PASS
    else
        ngspice_status=FAIL
        [ -f "$out/ngspice.log" ] || printf '%s\n' 'ngspice did not produce a log.' >"$out/ngspice.log"
    fi
else
    printf '%s\n' 'ngspice executable not installed on this host.' >"$out/ngspice.log"
fi

xyce_bin=
xyce_resolution=NOT_AVAILABLE
if [ -n "${XYCE:-}" ]; then
    case "$XYCE" in
        */*)
            if [ -d "$XYCE" ]; then
                if [ -x "$XYCE/bin/Xyce" ]; then
                    xyce_bin="$XYCE/bin/Xyce"
                elif [ -x "$XYCE/bin/xyce" ]; then
                    xyce_bin="$XYCE/bin/xyce"
                fi
            elif [ -x "$XYCE" ]; then
                xyce_bin=$XYCE
            fi
            ;;
        *)
            xyce_bin=$(command -v "$XYCE" 2>/dev/null || true)
            ;;
    esac
    if [ -n "$xyce_bin" ]; then
        xyce_resolution=AVAILABLE
    else
        xyce_resolution=FAIL
        printf 'XYCE override is not an executable or executable directory: %s\n' "$XYCE" >"$out/xyce.log"
    fi
else
    xyce_bin=$(command -v Xyce 2>/dev/null || command -v xyce 2>/dev/null || true)
    if [ -n "$xyce_bin" ]; then
        xyce_resolution=AVAILABLE
    else
        spack_bin=${SPACK:-}
        if [ -z "$spack_bin" ]; then
            spack_bin=$(command -v spack 2>/dev/null || true)
        fi
        if [ -z "$spack_bin" ] && [ -n "${SPACK_ROOT:-}" ] && [ -x "$SPACK_ROOT/bin/spack" ]; then
            spack_bin="$SPACK_ROOT/bin/spack"
        fi
        if [ -n "$spack_bin" ]; then
            if [ -n "${SPACK_ENV:-}" ]; then
                load_script=$("$spack_bin" -e "$SPACK_ENV" load --sh xyce 2>>"$out/xyce.log") || load_script=
            else
                load_script=$("$spack_bin" load --sh xyce 2>>"$out/xyce.log") || load_script=
            fi
            if [ -n "$load_script" ]; then
                eval "$load_script"
                xyce_bin=$(command -v Xyce 2>/dev/null || command -v xyce 2>/dev/null || true)
                if [ -n "$xyce_bin" ]; then
                    xyce_resolution=AVAILABLE
                fi
            fi
        else
            printf '%s\n' 'Xyce was not on PATH and no Spack executable was found (set SPACK_ROOT or SPACK).' >"$out/xyce.log"
        fi
    fi
fi

xyce_status=$xyce_resolution
if [ "$xyce_resolution" = AVAILABLE ]; then
    if (CDPATH= cd -- "$out" && "$xyce_bin" "$out/model_smoke.cir") >"$out/xyce.log" 2>&1; then
        xyce_status=PASS
    else
        xyce_status=FAIL
    fi
elif [ "$xyce_resolution" = NOT_AVAILABLE ]; then
    printf '%s\n' 'Xyce executable not available; set XYCE, or load a Spack environment with SPACK_ENV and SPACK_ROOT.' >>"$out/xyce.log"
fi

xschem_status=NOT_AVAILABLE
if command -v xschem >/dev/null 2>&1; then
    mkdir -p "$out/xschem"
    if (CDPATH= cd -- "$root" && xschem -x -r \
        --rcfile "$root/libs.tech/xschem/xschemrc" \
        -n --netlist_path "$out/xschem" \
        "$root/examples/nmos4_smoke.sch" -q) >"$out/xschem.log" 2>&1 \
        && [ -s "$out/xschem/nmos4_smoke.spice" ] \
        && grep -Eq '^M1[[:space:]]+D[[:space:]]+G[[:space:]]+S[[:space:]]+B[[:space:]]+nmos4([[:space:]]|$)' \
            "$out/xschem/nmos4_smoke.spice"; then
        xschem_status=PASS
    else
        xschem_status=FAIL
        [ -f "$out/xschem.log" ] || printf '%s\n' 'xschem did not produce a log.' >"$out/xschem.log"
    fi
else
    printf '%s\n' 'xschem executable not installed on this host.' >"$out/xschem.log"
fi

printf 'ngspice=%s\nxyce=%s\nxschem=%s\n' \
    "$ngspice_status" "$xyce_status" "$xschem_status" >"$out/status.txt"
cat "$out/status.txt"
if [ "$ngspice_status" = FAIL ] || [ "$xyce_status" = FAIL ] || [ "$xschem_status" = FAIL ]; then
    exit 1
fi
