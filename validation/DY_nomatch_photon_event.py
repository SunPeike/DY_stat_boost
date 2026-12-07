#!/usr/bin/env python3
import glob
import subprocess
import ROOT

ROOT.gROOT.SetBatch(True)

EOS = '/eos/user/p/peike/run3mixing_fullinfo'
PICO = '/net/cms11/cms11r0/pico/NanoAODv15/htozgamma_sequoia_v0/2024/mc/skim_llg/pico_llg_DYto2E*.root'
OUTPUT = 'DY_nomatch_pico_selected_2024El.root'

KEEP = [
    'run', 'lumiblock', 'event',
    'llphoton_*', 'll_*', 'el_*', 'mu_*',
    'photon_*',
    'njet', 'jet_*', 'dijet_*',
    'npv', 'met*', 'mht*',
    'w_*',
]

paths = subprocess.check_output(
    ['xrdfs', 'root://eosuser.cern.ch', 'ls', EOS], text=True
).splitlines()

paths = sorted(
    p for p in paths
    if '/no_match_ph_2024El_' in p and p.endswith('.root')
)

if not paths:
    raise RuntimeError('No EOS ROOT files found')

selected = set()

for i, path in enumerate(paths, 1):
    f = ROOT.TFile.Open('root://eosuser.cern.ch/' + path)
    if not f or f.IsZombie():
        raise RuntimeError('Cannot open: ' + path)

    tree = f.Get('tree')
    if not tree:
        raise RuntimeError('Missing tree: ' + path)

    for row in tree:
        selected.add((
            int(row.run),
            int(row.lumiblock),
            int(row.photon_event)
        ))

    f.Close()

    if i % 100 == 0 or i == len(paths):
        print(
            f'EOS: {i}/{len(paths)} files, '
            f'{len(selected)} unique events',
            flush=True
        )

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
