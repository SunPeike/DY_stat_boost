# Run 3 DY Event Mixing

## 0. Overview

The goal of Run 3 DY event mixing is to increase the statistical size of the DY background sample by combining pile-up photons and Z candidates from different events. Both the photon and Z samples are selected from DY events containing pile-up photons.

Photon and Z candidates are selected from PicoAOD files on the UCSB server, while MiniAOD information is used for photon truth matching on lxplus.

| Step | Task | Input | Output | Server |
|---|---|---|---|---|
| 1 | Photon selection | PicoAOD | Photon candidates | UCSB |
| 2 | Photon truth matching and PU photon selection | Photon candidates + MiniAOD | PU photon ROOT files | lxplus |
| 3 | Extract event IDs | PU photon ROOT files | PU Photon IDs | lxplus |
| 4 | Z selection | PicoAOD + PU photon IDs | Z candidates from PU-photon events | UCSB |
| 5 | Event mixing | PU photons + Z candidates | Mixing sample | lxplus |
| 6 | Validation | Original PU events + Mixing sample | Comparison plots | UCSB |

Events are matched between PicoAOD and MiniAOD using the `(run, lumi, event)` triplet.

CERNBox is used to transfer intermediate files between UCSB and lxplus.

The GGF and VBF categories are processed independently throughout the workflow.

The current production uses 2024 DY samples.

## 1. Photon Selection

`pico_script/DY_photon_producer.c`: Select photons. 

Electron fake photons are rejected.

### Input samples

All pico input files are taken directly from `skim_llg`.

```text
/net/cms11/cms11r0/pico/
└── NanoAODv15/
    └── htozgamma_sequoia_v0/
        └── 2024/mc/skim_llg/
            ├── pico_llg_DYto2E*.root
            ├── pico_llg_DYto2Mu*.root
            └── pico_llg_DYto2Tau*.root
```

### Environment setup and execution

On UCSB (cms37), enter the EL8 container:

```bash
source /cvmfs/cms.cern.ch/cmsset_default.sh

cmssw-el8 -B /net/cms2:/net/cms2 -B /net/cms11:/net/cms11 -B /net/cms18:/net/cms18
```

Inside the container, set up CMSSW:

```bash
source /cvmfs/cms.cern.ch/cmsset_default.sh

export WORKDIR=<workdir>

cd $WORKDIR/CMSSW_14_0_25/src
cmsenv

cd $WORKDIR/HZg/DY_stat_boost/pico_script
```

For example, my WORKDIR is:

```bash
export WORKDIR=/net/cms2/cms2r0/sun
```

The NanoAODv12 directory is a symbolic link to cms18,
so cms18 must also be mounted.

Run the photon producer:

```bash
root -l -b -q 'DY_photon_producer.c("2024","ggf")'
root -l -b -q 'DY_photon_producer.c("2024","vbf")'
```

Outputs:

- `DY_photon_2024_ggf.root`
- `DY_photon_2024_vbf.root`

### Check the output

```bash
root -l DY_photon_2024_ggf.root
```

Inside ROOT:

```cpp
tree->GetEntries()
tree->Print()
.q
```

`GetEntries()` returns the number of selected photon entries.
`Print()` displays the output tree structure.


### Transfer the output to CERNBox

Initialize a CMS grid proxy:

```bash
voms-proxy-init -voms cms -valid 192:00
```

Set your CERNBox working directory, for example:

```bash
export EOSDIR=/eos/user/p/peike/mixing_run3
for dir in photon truth_matching event_ids Z mixing validation; do
    xrdfs eosuser.cern.ch mkdir -p "$EOSDIR/$dir"
done
```

From `pico_script/`, upload the photon output:

```bash
xrdcp DY_photon_2024_ggf.root root://eosuser.cern.ch/${EOSDIR}/photon/
xrdcp DY_photon_2024_vbf.root root://eosuser.cern.ch/${EOSDIR}/photon/
```

The uploaded photon sample will be used for truth matching on lxplus.

## 2. Photon Truth Matching and Pile-up Photon Selection

`AOD_script/plugins/PUPhotonSelection.cc` takes the photon selected from 
pico and uses extra information from MiniAOD (see more in Input samples) 
to select PU photons.

Events are matched using `(run, lumiblock, event)`.

### Input samples

The MiniAOD datasets are obtained from the parent datasets of the
NanoAOD samples used in Step 1.

| Era | DY sample | MiniAOD processing campaign |
| --- | --- | --- |
| 2024 | DYto2E | RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-v4 |
| 2024 | DYto2Mu | RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-v6 |
| 2024 | DYto2Tau | RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-v7 |

The full dataset names are defined in `AOD_script/crab_submit.py`.

The pico photon ROOT files are read from CERNBox:

```text
mixing_run3/photon/DY_photon_<year>_<cat>.root
```

### Environment setup

On lxplus, do:

```bash
cmssw-el8
source /cvmfs/cms.cern.ch/cmsset_default.sh
export SCRAM_ARCH=el8_amd64_gcc12
cd ~/CMSSW_15_0_2/src
cmsenv
```

The repository is located at:

```text
CMSSW_15_0_2/src/HZg/DY_stat_boost/
```

### Plugin installation and compilation

One-time: Create the CMSSW package and link the plugin source directory
to the Git repository:

```bash
cd "$CMSSW_BASE/src/HZg"

mkdir -p PUPhotonSelection

ln -s ../DY_stat_boost/AOD_script/plugins PUPhotonSelection/plugins
```

This symbolic link ensures that CMSSW compiles the source code
maintained in the repository.

Compile the plugin:

```bash
cd "$CMSSW_BASE/src"
scram b -j 4
```

Recompilation is only required when the C++ source or BuildFile
is modified.

### CRAB submission

Initialize CRAB and the CMS grid proxy:

```bash
source /cvmfs/cms.cern.ch/crab3/crab.sh

voms-proxy-init -voms cms -valid 192:00
```

Keep the CRAB working directory outside the CMSSW release area
to avoid including historical task directories and sandboxes
in subsequent submissions.

```bash
mkdir -p ~/crab_projects_mixing_run3
```

Check the CERNBox input path and CRAB working directory
in `crab_submit.py` before submission.

```bash
cd "$CMSSW_BASE/src/HZg/DY_stat_boost/AOD_script"

python3 crab_submit.py 2024 ggf el
python3 crab_submit.py 2024 ggf mu
python3 crab_submit.py 2024 ggf tau

python3 crab_submit.py 2024 vbf el
python3 crab_submit.py 2024 vbf mu
python3 crab_submit.py 2024 vbf tau
```

Arguments:

- `year`: currently 2024.
- `cat`: `ggf` or `vbf`.
- `flavour`: `el`, `mu` or `tau`.

### Monitor CRAB tasks

```bash
for cat in ggf vbf; do
    for flavour in el mu tau; do
        crab status -d ~/crab_projects_mixing_run3/crab_DY_2024_${cat}_${flavour}
    done
done
```

Resubmit failed jobs when necessary, for example:

```bash
crab resubmit -d ~/crab_projects_mixing_run3/crab_DY_2024_vbf_mu
```

### Output

CRAB outputs are stored under the CERNBox working directory:

```text
mixing_run3/truth_matching/<year>/<cat>/<flavour>/
```

Each output ROOT file contains the selected pile-up photon candidates
in `photonTruth/tree`.

## 3. Extract Event IDs

To avoid recoiling photon, the Z bosons used in mixing are coming 
from events that contain PU photons. 
So the `(run, lumiblock, photon_event)` triplets from step 2 is 
extracted by `AOD_script/extract_event_ids.py` 

On lxplus:

```bash
cd "$CMSSW_BASE/src/HZg/DY_stat_boost/AOD_script"

python3 extract_event_ids.py 2024 ggf
python3 extract_event_ids.py 2024 vbf
```

The script reads all ROOT files under:

```text
mixing_run3/truth_matching/<year>/<cat>/
```

Outputs on CERNBox:

```text
mixing_run3/event_ids/DY_event_ids_2024_ggf.txt
mixing_run3/event_ids/DY_event_ids_2024_vbf.txt
```

## 4. Z Selection

`pico_script/DY_Z_producer.c`: Select Z candidates from events
containing selected pile-up photons.

Use the same input Pico samples and UCSB environment as in Step 1.

The event ID list is read directly from CERNBox:

```text
mixing_run3/event_ids/DY_event_ids_<year>_<cat>.txt
```

Run the Z producer from `pico_script/`:

```bash
root -l -b -q 'DY_Z_producer.c("2024","ggf")'
root -l -b -q 'DY_Z_producer.c("2024","vbf")'
```

Outputs:

- `DY_Z_2024_ggf.root`
- `DY_Z_2024_vbf.root`

Upload the Z samples to CERNBox:

```bash
export EOSDIR=/eos/user/p/peike/mixing_run3

xrdcp DY_Z_2024_ggf.root root://eosuser.cern.ch/${EOSDIR}/Z/
xrdcp DY_Z_2024_vbf.root root://eosuser.cern.ch/${EOSDIR}/Z/
```

## 5. Event Mixing

`event_mixing/DY_mixing.c`: Combine Z candidates and selected
pile-up photons to construct mixed Zgamma events.

On lxplus, set up CMSSW and run:

```bash
cd "$CMSSW_BASE/src/HZg/DY_stat_boost/event_mixing"

root -l -b -q 'DY_mixing.c("2024","ggf")'
root -l -b -q 'DY_mixing.c("2024","vbf")'
```

The photon inputs are read from all ROOT files under:

```text
mixing_run3/truth_matching/<year>/<cat>/
```

The Z inputs are read from:

```text
mixing_run3/Z/DY_Z_<year>_<cat>.root
```

The mixing samples are written directly to CERNBox:

```text
mixing_run3/mixing/DY_Zg_mixing_<year>_<cat>.root
```

The original event mixing algorithm is retained.

### 2024 production

| Category | PU photons | Z candidates | Mixed events |
|---|---:|---:|---:|
| GGF | 231766 | 184737 | 99360 |
| VBF | 25426 | 20220 | 9890 |

## 6. Validation

Compare the original DY events containing selected PU photons
with the mixed events.

Use the same UCSB environment as in Step 1.

```bash
cd "$WORKDIR/HZg/DY_stat_boost/validation"
```

### 6.1 Extract original PU events

`DY_nomatch_photon_event.py` reads the event ID lists produced
in Step 3 and retrieves the corresponding original Pico events.

No additional MiniAOD truth matching is performed.

```bash
python3 DY_nomatch_photon_event.py 2024 ggf
python3 DY_nomatch_photon_event.py 2024 vbf
```

Local outputs:

```text
DY_nomatch_pico_<year>_<cat>.root
```

### 6.2 Apply event selection

```bash
python3 make_nomatch_event_selection_deltaR.py 2024 ggf
python3 make_nomatch_event_selection_deltaR.py 2024 vbf
```

Selections:

- 80 < mll < 100 GeV
- mll + mllg > 185 GeV
- photon_pt / mllg > 15 / 110
- min DeltaR(lepton, photon) > 0.3
- njet >= 2 for VBF

The validation uses the first reconstructed photon and dilepton
candidate in the Pico event.

Local outputs:

```text
nomatch_event_selection_deltaR_<year>_<cat>.root
```

### 6.3 Compare distributions

```bash
python3 plot_bdt_input_all.py 2024 ggf
python3 plot_bdt_input_all.py 2024 vbf
```

The script compares unit-normalized distributions of BDT input
variables and additional kinematic variables.

- Red: original PU events (Nomatch).
- Green: mixed events.
- Ratio: Mixing / Nomatch.
- The llgamma mass distribution uses 30 bins from 90 to 180 GeV.

The default channel includes both ee and mumu events.

Optional channel-specific comparisons:

```bash
python3 plot_bdt_input_all.py 2024 ggf ee
python3 plot_bdt_input_all.py 2024 ggf mumu
python3 plot_bdt_input_all.py 2024 vbf ee
python3 plot_bdt_input_all.py 2024 vbf mumu
```

These channel selections refer to the reconstructed dilepton
flavour, not the flavour of the photon source event.

Plots are automatically uploaded to CERNBox:

```text
mixing_run3/validation/<year>/<cat>/
```

Validation is ongoing. Remaining shape discrepancies and
photon-source flavour dependence require further investigation.

## CERNBox Directory Structure

```text
mixing_run3/
├── photon/
│   └── DY_photon_<year>_<cat>.root
├── truth_matching/
│   └── <year>/<cat>/<flavour>/
├── event_ids/
│   └── DY_event_ids_<year>_<cat>.txt
├── Z/
│   └── DY_Z_<year>_<cat>.root
├── mixing/
│   └── DY_Zg_mixing_<year>_<cat>.root
└── validation/
    └── <year>/<cat>/
```

---

# Original Documentation

# DY_stat_boost
End-to-end scripts to generate more events for DY+fake events
## Pico script
Scripts use UCSB pico data format files to select certain events from 2016-2018 UL samples. Three event producers are:

* `producer_bitmap.c`: Select DY+fake baseline events, using a bit map branch. BDT evaluation requires a weight xml file, if BDT calculation is needed.
  * Output _baseline_pico.root_ file.
* `DY_photon_producer.c`: Select events only using photon object selection.
  * Output _photon_pico.root_ file.
* `DY_Z_producer_V2.c`: Select events only using Z related selection.
  * Output _Z_pico.root_ file.

## AOD script
To do truth matching of the recon photons, we need to pin down the events we want using event ID, run number and lumiblock matching between pico and AOD (or miniAOD).
### EDFilter setup
AOD (or miniAOD) has a format of Event Data Model (EDM) which requires us to use CMSSW to access and manipulate. To obtain the event ID of each AOD event, an EDFilter is needed. Please refer to this [twiki](https://twiki.cern.ch/twiki/bin/view/CMSPublic/SWGuideSkeletonCodeGenerator) on how to set up a filter.

In short, the setup code is as such
```
cd CMSSW/src
cmsenv
mkdir AODmacthing
mkedfltr EventIDFilter
```

In the filter, the event ID, run number, lumiblock of each AOD (or miiniAOD) event is compared with those of all the slected pico events. If the values matched, the AOD (or miniAOD) event will be saved in an output EDM file. Submit CRAB jobs to run the filter over a full set of dataset in `AODmacthing/EventIDFilter/python`. Two configuration files are needed, one for CMSSW to run and the other for CRAB job submission. Output files will be saved in the CERN box as specified in the CRAB config file.

Equivalent EDM files to the pico will be output 
  * ie. _baseline_AOD.root_ and _photon_AOD.root_.

One example of such event matching filter is at `AOD_script/EventIDFilter22` where we find the corresponding miniAOD events to the selected pico events for 2022 DY events passing the baseline selection.

For reference, the dataset versions of Run3 eras are the following:

|Era|Datasets|
|-|-|
|2022| `/DYto2L-2Jets_MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/Run3Summer22MiniAODv4-130X_mcRun3_2022_realistic_v5-v2/MINIAODSIM`, `/DYto2L-2Jets_MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/Run3Summer22MiniAODv4-130X_mcRun3_2022_realistic_v5_ext1-v1/MINIAODSIM`|
|2022EE|`/DYto2L-2Jets_MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6-v2/MINIAODSIM`, `/DYto2L-2Jets_MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6_ext1-v1/MINIAODSIM`|
|2023|`/DYto2L-2Jets_MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/Run3Summer23MiniAODv4-130X_mcRun3_2023_realistic_v14-v1/MINIAODSIM`|
|2023BPix|`/DYto2L-2Jets_MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/Run3Summer23MiniAODv4-130X_mcRun3_2023_realistic_v14-v1/MINIAODSIM`|
|2024|`/DYto2E-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-v4/MINIAODSIM`, `/DYto2Mu-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-v6/MINIAODSIM`|

### DY event classification 
The truth matching of the pico recon photon with the AOD truth particles happens here. Due to the large number of events we need to go through, we use CERN batch system, HTCondor, for the process.

Several truth matching processes are:

* `truth_matching_study_DY_truth_info.py`: Truth matching DY+fake baseline events using corresponding AOD events.
  * Branch `DY_class` specifies the event type:
    * 1: Pile-up event
    * 2: Jet photon event
    * 3: Other event
  * Branch `DY_class_jet` uses AK4 jets instead of gen photon to define types, same rules as `DY_class`.
* `truth_matching_study_DY_truth_info_miniAOD.py`: Truth matching DY+fake baseline events using corresponding miniAOD events.
  * Branch `DY_class` specifies the event type.
* `truth_matching_study_mixing.py`: Truth matching events only using photon object selection and output events containing pile-up photons.
  * The output events contain the photons that will be used in event mixing.

## Pile-up events - Event mixing
To generate more no match events, we mix the Z candidates from the events passing the lepton-related-only selection with pile-up photons from `truth_matching_study_mixing.py` process whose output is like _PU_photon_pico.root_. 

Event mixing process is implemented by `event_mixing/Zg_mixing_V2_vector.c`, which takes Z candidates and photons as inputs.
```
root 'Zg_mixing_V2_vector.c("PU_photon_pico.root", "Z_pico.root", "mixing_2017.root", "ggf")'
```
Variables of the new event are taken either from the Z event or photon event that are being mixed.   

The mixed events' error bars need extra cares and please use `plot_mixing_corrErrBar.c` to plot the corrected error bar.

## Jet photon events - Generator filter (CERN Condor)
Codes are originally from Jae-Bak's [repository](https://github.com/jaebak/produceMC/tree/UL). Refer to it for environment setup. I modified scripts to suit my need of mass generation.

Initialize your VOMS with
```
voms-proxy-init --voms cms --out $(pwd)/voms_proxy.txt -valid 172:0
```

The idea is plain and simple: use the same script that generates the central produced DY MC samples to generate more events, but apply a filter on the generator level to save time on the simulation and reconstruction. Go to the [DAS](https://cmsweb.cern.ch/das/) page to find the corresponding dataset and grap its production code from McM.

There are three files per production:
* `.sh`: where the generation happens, from GEN to NanoAOD.
* `.env`: where output and input file names reside.
* `.sub`: where Condor job settings are specified.

[Multithreading](https://twiki.cern.ch/twiki/bin/view/CMSPublic/WorkBookGenMultithread) is turned on for Madgraph and Pythia8. Import the gen filter files into the CMSSW and compile. 

__Notice__:
* No job submission is allowed from any EOS directory, so please put the repo in your AFS/workspace.
* The current gen filter only works with `CMSSW_10_6_X` and some changes are required for newer version of CMSSW.
* Right now the output NanoAOD files will be transferred to my EOS space. Please change `OUTPUT_DIR` to yours in `.env`.
* The job number is used as the random seed for event generation. Please change it to some other numbers in `.sub`.

## Match events - Generator filter (CRAB)
Need to have a CentOs7 container that supports `CMSSW10` and all the CRAB jobs should be submitted in that environment.
On lxplus, use a command like this ([reference](https://cms-sw.github.io/singularity.html)):
```
cmssw-el7
```
To set up the CMSSW:
* **RECOMMENDED:** cd to `/eos/project-h/htozg-dy-privatemc/CMSSW_10_6_40/src` and run `cmsenv; scram b`.
* ALTERNATIVE: Install `CMSSW10` and compile the generator filter and fragment files by running `setup.sh`.

Each era has a set of files. Take 2016 as an example, let's look at them:
* `2016DY.sh` : where the generation of new events only happens.
* `ConfigDY.py` : A minimal skeleton CMSSW config file, required by the CRAB config file and shared by all eras.
* `FrameworkJobReport.xml` : A minimal report file required by the CRAB config file and shared by all eras.
* `crabConfig2016.py` : the CRAB config file that you need to modify.

There is no need to modify the skeleton CMSSW config file or the shell script, but the CRAB config file.

In our shared CERN box, please create a directory for yourself, in my case, `/fanx`, and per year, create a dedicated folder such as `/2017`.

Inside the CRAB config file, there are some key lines and parameters that I will explain in the following, and the lines need modifications are in ***italics***:
* `config.General.workArea` : A directory will be create to hold the log files of your submissions.
* ***`config.General.requestName`*** : Need to be a unique name for each submission.
* `config.JobType.scriptExe` : Specify the shell script run in jobs.
* `config.Data.totalUnits = 10000` : Number of jobs = 10000. Each job will have a job number `njob` from 1 to 10k. CRAB only allows up to 10k jobs per submission.
* ***`config.JobType.scriptArgs = ['Nevents=10000', 'Tag=fanx1', 'DIR=YOURDIR/YEAR']`*** : `Nevents` should always be 10000 per job, but there is a tag at the end of the output NanoAOD file to distinguish different jobs, so please make a different tag for each submission. `DIR` is the directory that you want to transfer the outputs of this submission to.

Finally, submit the jobs to the CRAB:

```
crab submit -c crabConfig2016.py
```
## Guidance for the number of jobs

According to my rough estimation, 50k events requested will give us one event after the baseline and truth matching. I have this table for 1 fold of statistics:
|Era|Existing events after baseline|Number of jobs (10k events/job)|
|-|-|-|
|2016|5128|26000|
|2016APV|6439|33000|
|2017|13045|70000|
|2018|14056|80000|

For Run3, assuming jet photon events makes up 55% of total DY after baseline
|Era|Existing events after baseline|Number of jobs (10k events/job)|
|-|-|-|
|2022|13500|68000|
|2022EE|43700|219000|
|2023|15000|75000|
|2023BPix|10000|50000|
|2024|141000|707000|
## CRAB Job Guide (No-brainer Version)

**IMPORTANT:** You need to have your grid certificate installed, please go to this [page](https://twiki.cern.ch/twiki/bin/view/CMSPublic/WorkBookStartingGrid) and follow the steps. 

**NOTICE:** Another [repo](https://github.com/xingchen-fan/DY_filter_MC_submission/tree/main) is created just for Run3 MC job submission. Please go there!

Take a 2017 submission as an example:

1. Login to LXPLUS
2. git clone this repo.
3. Run `cmssw-el7`
4. `cd` to the prepared CMSSW dir in our CERNBOX
   ```
   cd /eos/project/h/htozg-dy-privatemc/CMSSW_10_6_40/src/
   ```
   and run `cmsenv; scram b`
5. Craete your own folder in our CERNBOX. Then create one folder per submission in your folder, i.e. `YOURDIR/2017`.
6. Back to the `CRAB_script/` of your local repo dir and run `submitter.sh`:
   ```
   ./submitter.sh crabConfig2017.py n DY2017 YOURDIR/2017 MYTAG
   ```
   where there are 5 arguments:
   * The CRAB config file you want to use.
   * The number of submissions you want to submit. `n` means **n*10k** jobs submitted here.
   * The name of the submission for monitoring. In each submission, a number will be added at the end of it so that the names are different.
   * The subdirectory in our CERNBOX where you want to download the output files to.
   * The tag at the end of the output root files. In each submission, a number will be added at the end of it so that the tags are different.
   

Now, you successfully submit **n** submissions of jobs and there will eventually be about **n***9500 output files (5% failure rate) in `/YOURDIR/2017` if everything goes as intended.

Three useful CRAB commands are
```
crab status -d crab_projects/crab_DY2017_1
```
which is to monitor the jobs. This command will provide some URL that you can open in your broswer such that you can monitor the jobs in a more intuitive way. If you keep that URL open, you don't need to log in to LXPLUS to monitor the jobs.
```
crab kill -d crab_projects/crab_DY2017_1
```
which is to kill a submission.

```
crab resubmit -d crab_projects/crab_DY2017_1
```
which is to resubmit failed jobs in a submission.


As I list in the table previously, we need 7 submissions (10k jobs each) to have one fold of 2017 DY statistics. Likewise, 3 submissions for 2016, 4 submissions for 2016APV and 7 submssions for 2018. DO NOT submit all these jobs together and you will lose your priority! Finish one year at a time and move on to the next year. 

If you finish all the years, congratulations! You help us increase the statistics by 1 fold! And you can create a sub-folder like `/1fold` in `/YOURDIR` and move all the root files to it, cleaning up `/YOURDIR`. Then you can move on to the next fold. 
