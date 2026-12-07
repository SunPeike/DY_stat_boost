import ROOT
import os
import subprocess

ROOT.gROOT.SetBatch(True)
ROOT.gStyle.SetOptStat(0)

# Input
f1 = ROOT.TFile.Open("nomatch_event_selection_deltaR.root")
f2 = ROOT.TFile.Open(
    "root://eosuser.cern.ch//eos/user/p/peike/run3mixing/DY_Zg_mixing_2024.root"
)

nomatch = f1.Get("tree")
mixing = f2.Get("tree")

output = "bdt_input_plots_summary"
os.makedirs(output, exist_ok=True)

# =================================================
# VARIABLES: edit here
# (expression, bins, xmin, xmax, selection)
# =================================================

variables = {
    "photon_pt": ("photon_pt[0]", 60, 0, 180, ""),
    "llphoton_costheta": ("llphoton_costheta[0]", 50, -1, 1, ""),
    "llphoton_cosTheta": ("llphoton_cosTheta[0]", 50, -1, 1, ""),
    "llphoton_pt_over_m": (
        "llphoton_pt[0]/llphoton_m[0]", 50, 0, 3, ""
    ),
    "lead_lepton_eta": ("LEPTON0", 50, -2.5, 2.5, ""),
    "sublead_lepton_eta": ("LEPTON1", 50, -2.5, 2.5, ""),
    "photon_eta": ("photon_eta[0]", 50, -2.5, 2.5, ""),
    "llphoton_psi": ("llphoton_psi[0]", 50, -3.2, 3.2, ""),
    "photon_idmva": ("photon_idmva[0]", 50, -1, 1, ""),
    "photon_drmin": ("photon_drmin[0]", 50, 0, 5, ""),
    "photon_drmax": ("photon_drmax[0]", 50, 0, 6, ""),
    "photon_jet1_dr": (
        "photon_jet1_dr[0]", 50, 0, 6, "njet>=1"
    ),
    "photon_zeppenfeld": (
        "photon_zeppenfeld[0]", 50, 0, 6, "njet>=2"
    ),
    "llphoton_dijet_dphi": (
        "abs(llphoton_dijet_dphi[0])", 50, 0, 3.2, "njet>=2"
    ),
    "llphoton_dijet_balance": (
        "llphoton_dijet_balance[0]", 50, 0, 3, "njet>=1"
    ),
    "jet_eta": ("jet_eta[0]", 50, -5, 5, "njet>=1"),
    "jet_m": ("jet_m[0]", 50, 0, 100, "njet>=1"),
    "jet_pt": ("jet_pt[0]", 60, 0, 250, "njet>=1"),
    "njet": ("njet", 10, -0.5, 9.5, "")
}


# =================================================
# Histogram
# =================================================

def make_hist(tree, name, expr, bins, xmin, xmax, cut):
    ROOT.gROOT.cd()
    h = ROOT.TH1F(name, "", bins, xmin, xmax)
    h.Sumw2()

    if expr.startswith("LEPTON"):
        idx = int(expr[-1])
        n = 0

        for branch, pid in [("el_eta", 11), ("mu_eta", 13)]:
            tmp = ROOT.TH1F(name + branch, "", bins, xmin, xmax)
            tmp.Sumw2()

            selection = "abs(ll_lepid[0])=={}".format(pid)
            if cut:
                selection += " && (" + cut + ")"

            n += tree.Draw(
                "{}[{}]>>{}".format(branch, idx, tmp.GetName()),
                selection, "goff"
            )
            h.Add(tmp)
    else:
        n = tree.Draw(
            "{}>>{}".format(expr, name), cut, "goff"
        )

    if h.Integral() > 0:
        h.Scale(1.0 / h.Integral())

    h.SetDirectory(0)
    return h, int(n)


# =================================================
# Plot all variables together
# =================================================

canvas = ROOT.TCanvas("c", "BDT inputs", 4500, 3200)
canvas.Divide(5, 4)

keep = []

for i, (name, (expr, bins, xmin, xmax, cut)) in enumerate(variables.items()):

    h1, n1 = make_hist(
        nomatch, "nomatch_" + name, expr, bins, xmin, xmax, cut
    )
    h2, n2 = make_hist(
        mixing, "mixing_" + name, expr, bins, xmin, xmax, cut
    )

    canvas.cd(i + 1)

    top = ROOT.TPad("top_" + name, "", 0, 0.3, 1, 1)
    bottom = ROOT.TPad("bottom_" + name, "", 0, 0, 1, 0.3)

    top.SetLeftMargin(0.17)
    top.SetBottomMargin(0.02)
    bottom.SetLeftMargin(0.17)
    bottom.SetBottomMargin(0.32)
    bottom.SetTopMargin(0.02)

    top.Draw()
    bottom.Draw()

    # Normalized distributions
    top.cd()

    h1.SetLineColor(ROOT.kRed + 1)
    h2.SetLineColor(ROOT.kGreen + 2)
    h1.SetLineWidth(1)
    h2.SetLineWidth(1)

    h1.SetTitle(name)
    h1.SetMinimum(0)
    h1.SetMaximum(1.4 * max(h1.GetMaximum(), h2.GetMaximum(), 0.001))
    h1.GetXaxis().SetLabelSize(0)

    h1.Draw("HIST")
    h2.Draw("HIST SAME")

    legend = ROOT.TLegend(0.42, 0.75, 0.96, 0.91)
    legend.SetBorderSize(0)
    legend.AddEntry(h1, "Nomatch (N={:,})".format(n1), "l")
    legend.AddEntry(h2, "Mixing (N={:,})".format(n2), "l")
    legend.Draw()

    # Ratio = Nomatch / Mixing
    bottom.cd()

    ratio = h1.Clone("ratio_" + name)
    ratio.SetDirectory(0)
    ratio.Divide(h2)
    ratio.SetTitle("")
    ratio.SetMinimum(0)
    ratio.SetMaximum(2)
    ratio.GetYaxis().SetTitle("N/M")
    ratio.GetYaxis().SetNdivisions(505)
    ratio.GetYaxis().SetTitleSize(0.10)
    ratio.GetYaxis().SetLabelSize(0.09)
    ratio.GetXaxis().SetTitle(name)
    ratio.GetXaxis().SetTitleSize(0.10)
    ratio.GetXaxis().SetLabelSize(0.09)
    ratio.Draw("E1")

    keep.extend([h1, h2, top, bottom, legend, ratio])

    print(
        "{}: Nomatch={:,}, Mixing={:,}".format(name, n1, n2),
        flush=True
    )


# =================================================
# Save
# =================================================

png = output + "/all_bdt_inputs_summary.png"
pdf = output + "/all_bdt_inputs_summary.pdf"

canvas.SaveAs(png)
canvas.SaveAs(pdf)

f1.Close()
f2.Close()

print("\nPlots saved locally.", flush=True)


# =================================================
# Automatically upload to CERNBox
# =================================================

destination = "/eos/user/p/peike/bdt_input_plots_summary"
server = "root://eosuser.cern.ch"

subprocess.run(
    ["eos", server, "mkdir", "-p", destination],
    check=True
)

for file in [png, pdf]:
    remote = server + "/" + destination + "/" + os.path.basename(file)
    subprocess.run(["xrdcp", "-f", file, remote], check=True)
    print("Uploaded:", os.path.basename(file), flush=True)

print("\nDone! CERNBox upload complete.")
