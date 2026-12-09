import os
import sys
from pathlib import Path

from CRABClient.UserUtilities import config
from CRABAPI.RawCommand import crabCommand

DYE = "/DYto2E-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8"
DYMU = "/DYto2Mu-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8"
DYTAU = "/DYto2Tau-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8"

EOSDIR = "/eos/user/p/peike/mixing_run3"
WORKAREA = os.path.expanduser("~/crab_projects_mixing_run3")
SCRIPT_DIR = Path(__file__).resolve().parent

if len(sys.argv) != 4:
    sys.exit("Usage: python3 crab_submit.py YEAR CAT FLAVOUR")

year = sys.argv[1]
cat = sys.argv[2]
flavour = sys.argv[3]

if cat not in ("ggf", "vbf"):
    sys.exit("Invalid category: " + cat)

if year == "2024":

    if flavour == "el":
        dataset = DYE + "/RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-v4/MINIAODSIM"

    elif flavour == "mu":
        dataset = DYMU + "/RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-v6/MINIAODSIM"

    elif flavour == "tau":
        dataset = DYTAU + "/RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-v7/MINIAODSIM"

    else:
        sys.exit("Invalid flavour: " + flavour)

else:
    sys.exit("Unsupported year: " + year)

tag = year + "_" + cat + "_" + flavour

photon_file = (
    "root://eosuser.cern.ch/" + EOSDIR
    + "/photon/DY_photon_" + year + "_" + cat + ".root"
)

output_file = "DY_photon_PU_" + tag + ".root"
request_name = "DY_" + tag

cfg = config()

cfg.General.requestName = request_name
cfg.General.workArea = WORKAREA
cfg.General.transferOutputs = True

cfg.JobType.pluginName = "Analysis"
cfg.JobType.psetName = str(
    SCRIPT_DIR / "PUPhotonSelection_cfg.py"
)

cfg.JobType.pyCfgParams = [
    "maxEvents=-1",
    "outputFile=" + output_file,
    "photonFile=" + photon_file,
]

cfg.JobType.outputFiles = [output_file]

cfg.Data.inputDataset = dataset
cfg.Data.inputDBS = "global"
cfg.Data.splitting = "FileBased"
cfg.Data.unitsPerJob = 100

cfg.Data.allowNonValidInputDataset = True
cfg.Data.publication = False
cfg.Data.outputDatasetTag = request_name

cfg.Data.outLFNDirBase = (
    "/store/user/peike/mixing_run3/truth_matching/"
    + year + "/" + cat + "/" + flavour
)

cfg.Site.storageSite = "T3_CH_CERNBOX"

print("Request: " + request_name)
print("Dataset: " + dataset)
print("Photon input: " + photon_file)
print("Output file: " + output_file)
print("Output directory: " + cfg.Data.outLFNDirBase)

sys.argv = [sys.argv[0]]

result = crabCommand("submit", config=cfg)

if result.get("commandStatus") != "SUCCESS":
    raise RuntimeError("Submission failed: " + str(result))
