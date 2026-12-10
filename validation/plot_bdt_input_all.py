import ROOT
import sys
import os
import math
import subprocess

ROOT.gROOT.SetBatch(True)
ROOT.gStyle.SetOptStat(0)
ROOT.gStyle.SetTitleFontSize(0.065)

CHANNEL = sys.argv[3] if len(sys.argv) > 3 else "all"

channel_cut = {
    "ee": "abs(ll_lepid[0])==11",
    "mumu": "abs(ll_lepid[0])==13",
    "all": ""
}[CHANNEL]

year = sys.argv[1]
cat = sys.argv[2]

base = "/eos/user/p/peike/mixing_run3"

nomatch_file = f"nomatch_event_selection_deltaR_{year}_{cat}.root"

mixing_file = (
    f"root://eosuser.cern.ch/{base}/mixing/"
    f"DY_Zg_mixing_{year}_{cat}.root"
)

output = f"bdt_input_plots_{year}_{cat}"

# ====================================================
# Variables, in the order shown in the ggF BDT table
#
# Each variable:
# (nomatch expression, mixing expression,
#  plot label, bins, xmin, xmax, selection)
#
# ROOT uses #theta, #phi, #gamma, etc.
# ====================================================

variables = {

    "llphoton_pt_over_m": (
        "llphoton_pt[0]/llphoton_m[0]",
        "llphoton_pt[0]/llphoton_m[0]",
        "p_{T,ll#gamma}/m_{ll#gamma}",
        50, 0, 3, ""
    ),

    "photon_idmva": (
        "photon_idmva[0]",
        "photon_idmva[0]",
        "#gamma ID MVA",
        50, 0, 1, ""
    ),

    "photon_energy_resolution": (
        "photon_energyErr[0]/(photon_pt[0]*cosh(photon_eta[0]))",
        "photon_ptErr",
        "#sigma_{E}(#gamma)/E(#gamma)",
        50, 0, 0.1, ""
    ),

    "lead_lepton_eta": (
        "LEPTON0",
        "LEPTON0",
        "#eta(l_{1})",
        50, -2.5, 2.5, ""
    ),

    "sublead_lepton_eta": (
        "LEPTON1",
        "LEPTON1",
        "#eta(l_{2})",
        50, -2.5, 2.5, ""
    ),

    "photon_eta": (
        "photon_eta[0]",
        "photon_eta[0]",
        "#eta(#gamma)",
        50, -2.5, 2.5, ""
    ),

    "photon_drmin": (
        "photon_drmin[0]",
        "photon_drmin[0]",
        "#DeltaR_{min}(#gamma,l)",
        50, 0, 5, ""
    ),

    "photon_drmax": (
        "photon_drmax[0]",
        "photon_drmax[0]",
        "#DeltaR_{max}(#gamma,l)",
        50, 0, 6, ""
    ),

    "llphoton_cosTheta": (
        "llphoton_cosTheta[0]",
        "llphoton_cosTheta[0]",
        "cos#Theta",
        50, -1, 1, ""
    ),

    "llphoton_costheta": (
        "llphoton_costheta[0]",
        "llphoton_costheta[0]",
        "cos#theta",
        50, -1, 1, ""
    ),

    "llphoton_psi": (
        "llphoton_psi[0]",
        "llphoton_psi[0]",
        "#phi",
        50, -3.2, 3.2, ""
    ),

    "jet_eta": (
        "jet_eta[0]",
        "jet_eta[0]",
        "#eta(j_{1})",
        50, -5, 5, "njet>=1"
    ),

    "jet_pt": (
        "jet_pt[0]",
        "jet_pt[0]",
        "p_{T}(j_{1}) [GeV]",
        60, 0, 250, "njet>=1"
    ),

    "sublead_jet_pt": (
        "jet_pt[1]",
        "jet_pt[1]",
        "p_{T}(j_{2}) [GeV]",
        60, 0, 250, "njet>=2"
    ),

    "dijet_deta": (
        "abs(jet_eta[0]-jet_eta[1])",
        "abs(jet_eta[0]-jet_eta[1])",
        "|#Delta#eta(j_{1},j_{2})|",
        50, 0, 10, "njet>=2"
    ),

    "dijet_dphi": (
        "acos(cos(jet_phi[0]-jet_phi[1]))",
        "acos(cos(jet_phi[0]-jet_phi[1]))",
        "|#Delta#phi(j_{1},j_{2})|",
        50, 0, 3.2, "njet>=2"
    ),

    "photon_jet1_dr": (
        "photon_jet1_dr[0]",
        "photon_jet1_dr[0]",
        "#DeltaR(j_{1},#gamma)",
        50, 0, 6,
        "njet>=1 && Length$(photon_jet1_dr)>0"
    ),

    "photon_jet2_dr": (
        "photon_jet2_dr[0]",
        "photon_jet2_dr[0]",
        "#DeltaR(j_{2},#gamma)",
        50, 0, 6,
        "njet>=2 && Length$(photon_jet2_dr)>0"
    ),

    "jet_m": (
        "jet_m[0]",
        "jet_m[0]",
        "m_{j_{1}} [GeV]",
        50, 0, 100, "njet>=1"
    ),

    "dijet_m": (
        "dijet_m",
        "dijet_m",
        "m_{jj} [GeV]",
        60, 0, 1200, "njet>=2"
    ),

    "njet": (
        "njet",
        "njet",
        "N_{jet}",
        7, -0.5, 6.5, ""
    ),

    "llphoton_jet1_dphi": (
        "acos(cos(llphoton_phi[0]-jet_phi[0]))",
        "acos(cos(llphoton_phi[0]-jet_phi[0]))",
        "|#Delta#phi(ll#gamma,j_{1})|",
        50, 0, 3.2, "njet>=1"
    ),

    "llphoton_dijet_dphi": (
        "abs(llphoton_dijet_dphi[0])",
        "abs(llphoton_dijet_dphi[0])",
        "|#Delta#phi(ll#gamma,jj)|",
        50, 0, 3.2, "njet>=2"
    ),

    "llphoton_dijet_balance": (
        "llphoton_dijet_balance[0]",
        "llphoton_dijet_balance[0]",
        "System p_{T} balance",
        50, 0, 1.5,
        "njet>=1 && Length$(llphoton_dijet_balance)>0"
    ),

    "photon_jet1_deta": (
        "abs(photon_eta[0]-jet_eta[0])",
        "abs(photon_eta[0]-jet_eta[0])",
        "|#eta(#gamma)-#eta(j_{1})|",
        50, 0, 6, "njet>=1"
    ),

    "photon_zeppenfeld": (
        "photon_zeppenfeld[0]",
        "photon_zeppenfeld[0]",
        "|#eta_{#gamma}-(#eta_{j1}+#eta_{j2})/2|",
        50, 0, 6, "njet>=2"
    ),

    "photon_met_dphi": (
        "acos(cos(photon_phi[0]-met_phi))",
        "acos(cos(photon_phi[0]-met_phi))",
        "|#Delta#phi(#gamma,p_{T}^{miss})|",
        50, 0, 3.2, ""
    ),

    # Extra variables

    "llphoton_m": (
        "llphoton_m[0]",
        "llphoton_m[0]",
        "m_{ll#gamma} [GeV]",
        30, 90, 180, ""
    ),

    "lead_lepton_pt": (
        "LEPTON_PT0",
        "LEPTON_PT0",
        "p_{T}(l_{1}) [GeV]",
        60, 0, 200, ""
    ),

    "sublead_lepton_pt": (
        "LEPTON_PT1",
        "LEPTON_PT1",
        "p_{T}(l_{2}) [GeV]",
        60, 0, 150, ""
    ),

    "photon_pt": (
        "photon_pt[0]",
        "photon_pt[0]",
        "p_{T}(#gamma) [GeV]",
        50, 0, 80, ""
    ),

    "photon_jet2_deta": (
        "abs(photon_eta[0]-jet_eta[1])",
        "abs(photon_eta[0]-jet_eta[1])",
        "|#eta(#gamma)-#eta(j_{2})|",
        50, 0, 6, "njet>=2"
    ),
}


variables.pop("photon_jet2_deta")

if cat == "ggf":
    for name in [
        "sublead_jet_pt",
        "dijet_deta",
        "dijet_dphi",
        "photon_jet2_dr",
        "dijet_m",
        "llphoton_dijet_dphi",
        "photon_zeppenfeld",
    ]:
        variables.pop(name)

elif cat == "vbf":
    for name in [
        "jet_eta",
        "jet_m",
        "llphoton_jet1_dphi",
        "photon_jet1_deta",
    ]:
        variables.pop(name)


def make_hist(tree, name, expr, bins, xmin, xmax, cut):
    ROOT.gROOT.cd()
    h = ROOT.TH1F(name, "", bins, xmin, xmax)
    h.Sumw2()

    selection = " && ".join(
        "({})".format(c)
        for c in [channel_cut, cut] if c
    )

    if expr.startswith("LEPTON"):
        idx = int(expr[-1])
        n = 0

        suffix = "pt" if expr.startswith("LEPTON_PT") else "eta"

        for branch, pid in [
            ("el_" + suffix, 11),
            ("mu_" + suffix, 13)
        ]:
            tmp = ROOT.TH1F(
                name + branch, "", bins, xmin, xmax
            )
            tmp.Sumw2()

            sel = " && ".join(
                "({})".format(c)
                for c in [
                    selection,
                    "abs(ll_lepid[0])=={}".format(pid)
                ] if c
            )

            count = tree.Draw(
                "{}[{}]>>{}".format(
                    branch, idx, tmp.GetName()
                ),
                sel, "goff"
            )

            n += count
            h.Add(tmp)

    else:
        n = tree.Draw(
            "{}>>{}".format(expr, name),
            selection, "goff"
        )

    if h.Integral() > 0:
        h.Scale(1.0 / h.Integral())

    h.SetDirectory(0)
    return h, int(n)


# ====================================================
# Input
# ====================================================

f1 = ROOT.TFile.Open(nomatch_file)
f2 = ROOT.TFile.Open(mixing_file)

nomatch = f1.Get("tree")
mixing = f2.Get("tree")

os.makedirs(output, exist_ok=True)

print("Channel:", CHANNEL, flush=True)

print(
    "Nomatch entries:",
    nomatch.GetEntries(channel_cut),
    flush=True
)

print(
    "Mixing entries:",
    mixing.GetEntries(channel_cut),
    flush=True
)


# ====================================================
# Plot
# ====================================================

ncols = 5
nrows = math.ceil(len(variables) / ncols)

canvas = ROOT.TCanvas(
    "c", "BDT inputs", 4500, 800 * nrows
)
canvas.Divide(ncols, nrows)

keep = []

for i, (name, config) in enumerate(variables.items()):

    expr_no, expr_mix, label, bins, xmin, xmax, cut = config

    h1, n1 = make_hist(
        nomatch, "nomatch_" + name,
        expr_no, bins, xmin, xmax, cut
    )

    h2, n2 = make_hist(
        mixing, "mixing_" + name,
        expr_mix, bins, xmin, xmax, cut
    )

    canvas.cd(i + 1)

    top = ROOT.TPad(
        "top_" + name, "", 0, 0.3, 1, 1
    )
    bottom = ROOT.TPad(
        "bottom_" + name, "", 0, 0, 1, 0.3
    )

    top.SetLeftMargin(0.17)
    top.SetBottomMargin(0.02)

    bottom.SetLeftMargin(0.17)
    bottom.SetBottomMargin(0.32)
    bottom.SetTopMargin(0.02)

    top.Draw()
    bottom.Draw()

    # Main histograms
    top.cd()

    h1.SetLineColor(ROOT.kRed + 1)
    h2.SetLineColor(ROOT.kGreen + 2)

    h1.SetLineWidth(1)
    h2.SetLineWidth(1)

    h1.SetTitle(label)
    h1.SetMinimum(0)
    h1.SetMaximum(
        1.4 * max(
            h1.GetMaximum(),
            h2.GetMaximum(),
            0.001
        )
    )

    h1.GetXaxis().SetLabelSize(0)

    h1.Draw("HIST")
    h2.Draw("HIST SAME")

    legend = ROOT.TLegend(
        0.42, 0.75, 0.96, 0.91
    )
    legend.SetBorderSize(0)

    legend.AddEntry(
        h1, "Nomatch (N={:,})".format(n1), "l"
    )
    legend.AddEntry(
        h2, "Mixing (N={:,})".format(n2), "l"
    )
    legend.Draw()

    # Ratio
    bottom.cd()

    ratio = h2.Clone("ratio_" + name)
    ratio.SetDirectory(0)
    ratio.Divide(h1)

    ratio.SetTitle("")
    ratio.SetMinimum(0)
    ratio.SetMaximum(2)

    ratio.GetYaxis().SetTitle("M/N")
    ratio.GetYaxis().SetNdivisions(505)
    ratio.GetYaxis().SetTitleSize(0.10)
    ratio.GetYaxis().SetLabelSize(0.09)

    ratio.GetXaxis().SetTitle(label)
    ratio.GetXaxis().SetTitleSize(0.10)
    ratio.GetXaxis().SetLabelSize(0.09)

    ratio.Draw("E1")

    keep.extend([
        h1, h2, top, bottom, legend, ratio
    ])

    print(
        "{}: Nomatch={:,}, Mixing={:,}".format(
            name, n1, n2
        ),
        flush=True
    )


# ====================================================
# Save
# ====================================================

png = "{}/all_bdt_inputs_summary_{}.png".format(
    output, CHANNEL
)
pdf = "{}/all_bdt_inputs_summary_{}.pdf".format(
    output, CHANNEL
)

canvas.SaveAs(png)
canvas.SaveAs(pdf)

f1.Close()
f2.Close()

print("Plots saved:", pdf, flush=True)


# ====================================================
# Upload to CERNBox
# ====================================================

destination = f"{base}/validation/{year}/{cat}"

subprocess.run(
    ["xrdfs", "eosuser.cern.ch", "mkdir", "-p", destination],
    check=True
)

for src in [png, pdf]:
    remote = (
        "root://eosuser.cern.ch/"
        + destination + "/"
        + os.path.basename(src)
    )

    subprocess.run(
        ["xrdcp", "-f", src, remote],
        check=False
    )

