import ROOT

ROOT.gROOT.SetBatch(True)

# Pico events matched by (run, lumiblock, event)
f = ROOT.TFile.Open(
    "root://eosuser.cern.ch//eos/user/p/peike/run3mixing_fullinfo/DY_nomatch_pico_selected_2024El.root"
)
t = f.Get("tree")

# Keep all original Pico branches
out = ROOT.TFile("nomatch_event_selection_deltaR.root", "RECREATE")
selected = t.CloneTree(0)
selected.SetName("tree")

n = t.GetEntries()
passed = 0

for i in range(n):
    t.GetEntry(i)

    if (i + 1) % 10000 == 0:
        print("Processed {}/{} | selected {}".format(
            i + 1, n, passed), flush=True)

    if not (t.photon_pt.size() and t.photon_drmin.size()
            and t.ll_m.size() and t.llphoton_m.size()):
        continue

    pt = t.photon_pt[0]
    mll = t.ll_m[0]
    mllg = t.llphoton_m[0]
    dr = t.photon_drmin[0]

    if not (80 < mll < 100):
        continue
    if not (mll + mllg > 185):
        continue
    if not (pt / mllg > 15. / 110.):
        continue
    if not (dr > 0.3):
        continue

    selected.Fill()
    passed += 1

out.cd()
selected.Write()
out.Close()
f.Close()

print("Total events:", n)
print("Selected events:", passed)
print("Saved: nomatch_event_selection_deltaR.root")
