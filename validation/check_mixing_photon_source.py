#!/usr/bin/env python3
import ROOT
import math
import time
import csv
import bisect
from collections import Counter

ROOT.gROOT.SetBatch(True)

SOURCE = "DY_nomatch_photon_BDT_2024El.root"
MIXING = (
    "root://eosuser.cern.ch//eos/user/p/peike/"
    "run3mixing/DY_Zg_mixing_2024.root"
)

OUTPUT = "mixing_photon_source_validation.csv"
PROGRESS = 10000


def dphi(a, b):
    return abs(math.atan2(math.sin(a-b), math.cos(a-b)))


def progress(label, done, total, started, counts=None):
    elapsed = time.time() - started
    speed = done / elapsed if elapsed > 0 else 0
    pct = 100.0 * done / total if total else 0
    extra = ""
    if counts is not None:
        extra = " | matched={} unmatched={} ambiguous={}".format(
            counts["matched"],
            counts["unmatched"],
            counts["ambiguous"]
        )
    print(
        "[{}] {:,}/{:,} ({:.1f}%) | {:.0f} entries/s{}".format(
            label, done, total, pct, speed, extra
        ),
        flush=True
    )


def open_tree(filename):
    print("Opening:", filename, flush=True)
    f = ROOT.TFile.Open(filename)
    if not f or f.IsZombie():
        raise RuntimeError("Cannot open " + filename)
    t = f.Get("tree")
    if not t:
        raise RuntimeError("Missing tree in " + filename)
    print("Entries:", t.GetEntries(), flush=True)
    return f, t


# =====================================================
# 1. Read verified nomatch source photons
# =====================================================

fs, ts = open_tree(SOURCE)

source = []
source_stats = Counter()
start = time.time()

for i in range(ts.GetEntries()):
    ts.GetEntry(i)

    ip = int(ts.photon_index)
    sig = int(ts.photon_sig)

    pt = float(ts.photon_pt)
    eta = float(ts.photon_eta)
    phi = float(ts.photon_phi)

    if not all(math.isfinite(x) for x in (pt, eta, phi)):
        raise RuntimeError(
            "Invalid source photon kinematics at entry {}".format(i)
        )

    source.append((pt, eta, phi, ip, sig))
    source_stats["total"] += 1

    if ip == 0:
        source_stats["index0"] += 1

    if sig == 1:
        source_stats["sig_pass"] += 1

    if (i+1) % PROGRESS == 0:
        progress("Source", i+1, ts.GetEntries(), start)

progress("Source", ts.GetEntries(), ts.GetEntries(), start)

# Sort by pt for fast candidate lookup
source.sort(key=lambda x: x[0])
source_pts = [x[0] for x in source]

print("\n=== SOURCE SAMPLE ===", flush=True)
print("Total:", source_stats["total"])
print("Index 0:", source_stats["index0"])
print("photon_sig true:", source_stats["sig_pass"])

fs.Close()


# =====================================================
# 2. Match mixing photons to source photons
# =====================================================

fm, tm = open_tree(MIXING)

for branch in ("photon_pt", "photon_eta", "photon_phi"):
    if not tm.GetBranch(branch):
        raise RuntimeError("Missing mixing branch " + branch)

counts = Counter()
matched_source = set()
start = time.time()

with open(OUTPUT, "w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow([
        "mixing_entry",
        "mixing_pt",
        "mixing_eta",
        "mixing_phi",
        "match_status",
        "source_index",
        "source_photon_sig",
        "n_matches"
    ])

    for i in range(tm.GetEntries()):
        tm.GetEntry(i)
        counts["total"] += 1

        pts = tm.photon_pt
        etas = tm.photon_eta
        phis = tm.photon_phi

        if not (
            len(pts) == len(etas) == len(phis) == 1
        ):
            counts["bad_multiplicity"] += 1
            writer.writerow([
                i, "", "", "",
                "bad_multiplicity", "", "", 0
            ])
            continue

        pt = float(pts[0])
        eta = float(etas[0])
        phi = float(phis[0])

        if not all(math.isfinite(x) for x in (pt, eta, phi)):
            counts["invalid_kinematics"] += 1
            writer.writerow([
                i, pt, eta, phi,
                "invalid_kinematics", "", "", 0
            ])
            continue

        # Find nearby source photons by pt
        # Upper-bound tolerance: max(0.05, 0.002*pt)
        # Slightly enlarged for safe candidate discovery.
        window = max(0.06, 0.0021*abs(pt))

        left = bisect.bisect_left(source_pts, pt-window)
        right = bisect.bisect_right(source_pts, pt+window)

        matches = []

        for j in range(left, right):
            spt, seta, sphi, sip, ssig = source[j]

            if abs(spt-pt) > max(0.05, 0.002*abs(spt)):
                continue

            if abs(seta-eta) > 0.002:
                continue

            if dphi(sphi, phi) > 0.002:
                continue

            matches.append(j)

        if len(matches) == 0:
            counts["unmatched"] += 1
            status = "unmatched"
            sip = ""
            ssig = ""

        elif len(matches) == 1:
            counts["matched"] += 1
            j = matches[0]
            sip = source[j][3]
            ssig = source[j][4]
            matched_source.add(j)

            if sip == 0:
                counts["matched_index0"] += 1
            else:
                counts["matched_nonzero_index"] += 1

            if ssig == 1:
                counts["matched_sig_pass"] += 1
            else:
                counts["matched_sig_fail"] += 1

            status = "unique_match"

        else:
            counts["ambiguous"] += 1
            status = "ambiguous"
            sip = ""
            ssig = ""

            if all(source[j][3] == 0 for j in matches):
                counts["ambiguous_all_index0"] += 1

        writer.writerow([
            i, pt, eta, phi,
            status, sip, ssig, len(matches)
        ])

        if (i+1) % PROGRESS == 0:
            progress(
                "Mixing", i+1,
                tm.GetEntries(), start, counts
            )

progress("Mixing", tm.GetEntries(), tm.GetEntries(), start, counts)

print("\n=== FINAL VALIDATION ===", flush=True)

for key in (
    "total",
    "matched",
    "matched_index0",
    "matched_nonzero_index",
    "matched_sig_pass",
    "matched_sig_fail",
    "unmatched",
    "ambiguous",
    "ambiguous_all_index0",
    "bad_multiplicity",
    "invalid_kinematics"
):
    print("{:28s}: {:,}".format(key, counts[key]))

print("\nUnique source photons used:", len(matched_source))

total = counts["total"]
if total:
    print(
        "Unique matching fraction: {:.2f}%".format(
            100.0*counts["matched"]/total
        )
    )
    print(
        "Verified index-0 fraction of all mixing entries: {:.2f}%".format(
            100.0*counts["matched_index0"]/total
        )
    )

print("Output:", OUTPUT)

fm.Close()
