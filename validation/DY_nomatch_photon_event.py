#!/usr/bin/env python3
import glob
import sys
import subprocess
import ROOT

ROOT.gROOT.SetBatch(True)

year = sys.argv[1]
cat = sys.argv[2]

EOS = "/eos/user/p/peike/mixing_run3"

if year == "2024":
    PICO = "/net/cms11/cms11r0/pico/NanoAODv15/htozgamma_sequoia_v0/2024/mc/skim_llg/pico_llg_DYto2*.root"

OUTPUT = f"DY_nomatch_pico_{year}_{cat}.root"

KEEP = [
    'run', 'lumiblock', 'event',
    'llphoton_*', 'll_*', 'el_*', 'mu_*',
    'photon_*',
    'njet', 'jet_*', 'dijet_*',
    'npv', 'met*', 'mht*',
    'w_*',
]

event_ids = subprocess.check_output(
    ["xrdfs", "eosuser.cern.ch", "cat",
     f"{EOS}/event_ids/DY_event_ids_{year}_{cat}.txt"],
    text=True
).splitlines()

selected = set(
    tuple(map(int, line.split(":")))
    for line in event_ids
)

print(f"Selected event IDs: {len(selected)}", flush=True)

pico_files = sorted(glob.glob(PICO))

if not pico_files:
    raise RuntimeError('No Pico ROOT files found')

chain = ROOT.TChain('tree')
for path in pico_files:
    chain.Add(path)

chain.SetBranchStatus('*', 0)
for branch in KEEP:
    chain.SetBranchStatus(branch, 1)

out = ROOT.TFile(OUTPUT, 'RECREATE')
newtree = chain.CloneTree(0)

scanned = 0
matched = 0
last_file = -1

for row in chain:
    scanned += 1

    if (
        int(row.run),
        int(row.lumiblock),
        int(row.event)
    ) in selected:
        newtree.Fill()
        matched += 1

    file_index = chain.GetTreeNumber()

    if file_index != last_file:
        last_file = file_index

        if (file_index + 1) % 100 == 0:
            print(
                f'Pico: {file_index + 1}/{len(pico_files)} files, '
                f'{scanned} events scanned, {matched} matched',
                flush=True
            )

print(
    f'Pico finished: {scanned} scanned, {matched} matched',
    flush=True
)

out.cd()
newtree.Write()
out.Close()
