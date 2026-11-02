#!/usr/bin/env python3
"""Check whether a set of nets can be assigned to the 9T frame's tracks.

A track is a horizontal band on one layer. Two nets may share a track only if
their x spans do not overlap. Vertical risers exist on MET2 for every terminal;
two risers of different nets need 1.0 um in x when their y ranges overlap.

The solver is a backtracking assignment over (track, riser column) choices and
reports the first legal plan, or that none exists.
"""
from itertools import product

TRACK_HEIGHT = 2.0
TRACK_PITCH = 1.0
MET1_SPACE = 0.8
RISER_WIDTH = 1.0
RISER_SPACE = 1.0


class Net:
    def __init__(self, name, terminals):
        self.name = name
        self.terminals = terminals           # [(x, y_low, y_high)] on MET1 pads
        self.xmin = min(t[0] for t in terminals)
        self.xmax = max(t[0] for t in terminals)


def tracks_ok(a, b):
    """Two tracks on the same layer are legal if their y ranges keep the pitch."""
    return a[1] - b[2] >= TRACK_PITCH or b[1] - a[2] >= TRACK_PITCH


def risers_ok(net_a, col_a, track_a, net_b, col_b, track_b):
    if abs(col_a - col_b) < RISER_WIDTH + RISER_SPACE:
        # x columns too close: only legal if the y ranges are disjoint
        lo_a = min(t[1] for t in net_a.terminals + [(0, track_a[1], track_a[2])])
        lo_b = min(t[1] for t in net_b.terminals + [(0, track_b[1], track_b[2])])
        hi_a = max(t[2] for t in net_a.terminals + [(0, track_a[1], track_a[2])])
        hi_b = max(t[2] for t in net_b.terminals + [(0, track_b[1], track_b[2])])
        return hi_a + TRACK_PITCH <= lo_b or hi_b + TRACK_PITCH <= lo_a
    return True


def solve(nets, tracks):
    """nets: list[Net]; tracks: list[(layer, y_low, y_high)]. Returns plan or None.

    Each terminal may pick its own riser column inside its pad, so a net's
    risers are not forced onto one x. Risers of different nets must keep 1.0 um
    in x whenever their vertical extents overlap.
    """
    order = sorted(range(len(nets)), key=lambda i: -(nets[i].xmax - nets[i].xmin))
    plan = {}

    def riser_extent(index, track, terminal):
        lo = min(terminal[1], track[1])
        hi = max(terminal[2], track[2])
        return lo, hi

    def compatible(index, track, columns):
        for other, (other_track, other_columns) in plan.items():
            if other_track[0] == track[0] and not tracks_ok(track, other_track):
                return False
            a, b = nets[other], nets[index]
            if other_track == track:
                # Two nets may share one track only if their x spans are disjoint.
                if not (a.xmax + TRACK_PITCH <= b.xmin or b.xmax + TRACK_PITCH <= a.xmin):
                    return False
            for ti, col in columns.items():
                lo, hi = riser_extent(index, track, b.terminals[ti])
                for tj, other_col in other_columns.items():
                    if abs(col - other_col) >= RISER_WIDTH + RISER_SPACE:
                        continue
                    olo, ohi = riser_extent(other, other_track, a.terminals[tj])
                    if not (hi + TRACK_PITCH <= olo or ohi + TRACK_PITCH <= lo):
                        return False
        return True

    def choices(terminal):
        x = terminal[0]
        return [x - 0.8, x - 0.4, x, x + 0.4, x + 0.8]

    def search(position):
        if position == len(order):
            return True
        index = order[position]
        net = nets[index]
        for track in tracks:
            for combo in product(*[choices(term) for term in net.terminals]):
                columns = {ti: col for ti, col in enumerate(combo)}
                if compatible(index, track, columns):
                    plan[index] = (track, columns)
                    if search(position + 1):
                        return True
                    del plan[index]
        return False

    return dict(plan) if search(0) else None


def legal_via2_centres(tracks, forbidden):
    """A VIA2 must sit inside its track and clear of the diffusion contact rows."""
    legal = []
    for track in tracks:
        centre = (track[1] + track[2]) / 2.0
        if all(not (low <= centre <= high) for low, high in forbidden):
            legal.append(track)
    return legal


def report(name, nets, tracks):
    plan = solve(nets, tracks)
    if plan is None:
        print("%s: NO legal assignment over %d tracks" % (name, len(tracks)))
        return None
    print("%s: assignment found" % name)
    for index, (track, columns) in sorted(plan.items()):
        columns_text = ", ".join("%.2f" % value for value in columns.values())
        print("   %-4s %-4s y=%.2f..%.2f  risers at %s"
              % (nets[index].name, track[0], track[1], track[2], columns_text))
    return plan


if __name__ == "__main__":
    # LATCHSRX1 at 54.4 um: NAND2 9.6 + NAND3 16 + NAND3 16 + NAND2 9.6 with 3.2
    # of slack used to separate the cross-coupled pair.
    lat = [
        Net("n1", [(4.8, 6.9, 22.2), (11.2, 9.9, 13.7), (27.2, 9.9, 13.7)]),
        Net("n2", [(14.4, 6.9, 22.2), (43.2, 9.9, 13.7)]),
        Net("Q", [(30.6, 9.9, 13.7), (40.0, 9.9, 13.7)]),
        Net("QB", [(46.4, 9.9, 13.7), (24.0, 9.9, 13.7)]),
    ]
    trk = [("MET2", 11.4, 13.4), ("MET3", 14.4, 16.4), ("MET3", 17.4, 19.4),
           ("MET3", 20.4, 22.4)]
    # VIA2 centres inside these y ranges would land on a CONT row: gate contacts
    # 10.5..11.1 and PMOS source/drain 18.6..21.6, each with 0.6 spacing plus the
    # 0.4 half-via.
    forbidden = [(9.5, 12.1), (17.6, 22.6)]
    usable = legal_via2_centres(trk, forbidden)
    print("tracks with a legal VIA2 centre: %d of %d" % (len(usable), len(trk)))
    for track in trk:
        centre = (track[1] + track[2]) / 2.0
        state = "legal" if track in usable else "VIA2 blocked"
        print("   %-4s y=%.1f..%.1f centre %.1f: %s"
              % (track[0], track[1], track[2], centre, state))
    report("LATCHSRX1 (all tracks)", lat, trk)
    report("LATCHSRX1 (VIA2-legal tracks only)", lat, usable)
