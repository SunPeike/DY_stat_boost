import os
import sys
import subprocess
from pathlib import Path

DY = "/DYto2L-2Jets_MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8"
DYE = "/DYto2E-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8"
DYMU = "/DYto2Mu-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8"

DATASETS = {
    "2022": {
        "2022": DY + "/Run3Summer22MiniAODv4-130X_mcRun3_2022_realistic_v5-v5/MINIAODSIM",
        "2022_ext": DY + "/Run3Summer22MiniAODv4-130X_mcRun3_2022_realistic_v5_ext1-v2/MINIAODSIM",
    },

    "2022EE": {
        "2022EE": DY + "/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6-v2/MINIAODSIM",
        "2022EE_ext": DY + "/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6_ext1-v1/MINIAODSIM",
    },

    "2023": {
        "2023": DY + "/Run3Summer23MiniAODv4-130X_mcRun3_2023_realistic_v14-v1/MINIAODSIM",
    },

    "2023BPix": {
        "2023BPix": DY + "/Run3Summer23BPixMiniAODv4-130X_mcRun3_2023_realistic_postBPix_v2-v3/MINIAODSIM",
    },

    "2024": {
        "2024El": DYE + "/RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-v4/MINIAODSIM",
        "2024Mu": DYMU + "/RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-v6/MINIAODSIM",
    },
}

EOSDIR = "/eos/user/p/peike/mixing_run3"
WORKAREA = os.path.expanduser("~/crab_projects_mixing_run3")
SCRIPT_DIR = Path(__file__).resolve().parent


def submit(year, sample):

    from CRABClient.UserUtilities import config
    from CRABAPI.RawCommand import crabCommand

    photon_file = (
        "root://eosuser.cern.ch/" + EOSDIR
        + "/photon/DY_photon_" + year + "_ggf.root"
    )

    output_file = "photon_truth_" + sample + ".root"
    request_name = "DY_" + sample + "_truth_v2"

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

    cfg.Data.inputDataset = DATASETS[year][sample]
    cfg.Data.inputDBS = "global"
    cfg.Data.splitting = "FileBased"
    cfg.Data.unitsPerJob = 100

    cfg.Data.allowNonValidInputDataset = True
    cfg.Data.publication = False
    cfg.Data.outputDatasetTag = request_name

    cfg.Data.outLFNDirBase = (
        "/store/user/peike/mixing_run3/truth_matching/"
        + year + "/" + sample
    )

    cfg.Site.storageSite = "T3_CH_CERNBOX"

    result = crabCommand("submit", config=cfg)
    if result.get("commandStatus") != "SUCCESS":
        raise RuntimeError("Submission failed: " + str(result))


if __name__ == "__main__":

    if len(sys.argv) not in (2, 3) or sys.argv[1] not in DATASETS:
        sys.exit("Usage: python3 crab_submit.py YEAR [SAMPLE]")

    year = sys.argv[1]

    if len(sys.argv) == 3:
        sample = sys.argv[2]

        if sample not in DATASETS[year]:
            sys.exit("Invalid sample: " + sample)

        sys.argv = [sys.argv[0]]
        submit(year, sample)

    else:
        for sample in DATASETS[year]:

            print("\nSubmitting " + sample, flush=True)

            subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "crab_submit.py"),
                 year, sample],
                check=True
            )
