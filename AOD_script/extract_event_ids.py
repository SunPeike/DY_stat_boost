import ROOT
import sys
import glob

year = sys.argv[1]
cat = sys.argv[2]

base = "/eos/user/p/peike/mixing_run3"

files = glob.glob(
    f"{base}/truth_matching/{year}/{cat}/**/*.root",
    recursive=True
)

with open(f"{base}/event_ids/DY_event_ids_{year}_{cat}.txt", "w") as out:
    for path in files:
        f = ROOT.TFile.Open(path)
        tree = f.Get("photonTruth/tree")

        for entry in tree:
            out.write(f"{entry.run}:{entry.lumiblock}:{entry.photon_event}\n")

        f.Close()
