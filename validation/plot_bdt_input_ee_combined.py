import ROOT
import os
import math
import subprocess

ROOT.gROOT.SetBatch(True)
ROOT.gStyle.SetOptStat(0)
ROOT.gStyle.SetTitleFontSize(0.07)

f1 = ROOT.TFile.Open("nomatch_event_selection_deltaR.root")
f2 = ROOT.TFile.Open(
    "root://eosuser.cern.ch//eos/user/p/peike/run3mixing/DY_Zg_mixing_2024El_PU_selected_original_algo.root"
)

f3 = ROOT.TFile.Open(
    "root://eosuser.cern.ch//eos/user/p/peike/"
    "el_ph_removal/combined/"
    "DY_Zg_mixing_2024El_PU_selected_combined.root"
)

for f in (f1, f2, f3):
    if not f or f.IsZombie() or f.TestBit(ROOT.TFile.kRecovered):
        raise RuntimeError("Invalid input ROOT file")

nomatch = f1.Get("tree")
mixing = f2.Get("tree")
mixing_new = f3.Get("tree")

assert nomatch and mixing and mixing_new
assert mixing_new.GetEntries() == 43026

print("New mixing ee:",
      mixing_new.GetEntries("abs(ll_lepid[0])==11"),
      flush=True)

mixing_selection = "abs(ll_lepid[0])==11"

output = "bdt_input_plots_2024El_combined"
os.makedirs(output, exist_ok=True)

# name: (nomatch, mixing, label, bins, xmin, xmax, selection)

variables = {

    "photon_met_dphi": (
        "acos(cos(photon_phi[0]-met_phi))",
        "acos(cos(photon_phi[0]-met_phi))",
        "|#Delta#phi(#gamma,p_{T}^{miss})|",
        50, 0, 3.2, ""
    ),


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
        "el_eta[0]",
        "el_eta[0]",
        "#eta(e_{1})",
        50, -2.5, 2.5, ""
    ),

    "sublead_lepton_eta": (
        "el_eta[1]",
        "el_eta[1]",
        "#eta(e_{2})",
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
        "#DeltaR_{min}(#gamma,e)",
        50, 0, 5, ""
    ),

    "photon_drmax": (
        "photon_drmax[0]",
        "photon_drmax[0]",
        "#DeltaR_{max}(#gamma,e)",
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

    "llphoton_phi": (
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

    "llphoton_m": (
        "llphoton_m[0]",
        "llphoton_m[0]",
        "m_{ee#gamma} [GeV]",
        60, 90, 180, ""
    ),

    "photon_pt": (
        "photon_pt[0]",
        "photon_pt[0]",
        "p_{T}(#gamma) [GeV]",
        50, 0, 80, ""
    ),

    "lead_lepton_pt": (
        "el_pt[0]",
        "el_pt[0]",
        "p_{T}(e_{1}) [GeV]",
        60, 0, 200, ""
    ),

    "sublead_lepton_pt": (
        "el_pt[1]",
        "el_pt[1]",
        "p_{T}(e_{2}) [GeV]",
        60, 0, 150, ""
    ),

    "photon_jet2_deta": (
        "abs(photon_eta[0]-jet_eta[1])",
        "abs(photon_eta[0]-jet_eta[1])",
        "|#eta(#gamma)-#eta(j_{2})|",
        50, 0, 6, "njet>=2"
    ),
}


def make_hist(tree, name, expr, bins, xmin, xmax, selection):
    ROOT.gROOT.cd()

    h = ROOT.TH1F(name, "", bins, xmin, xmax)
    h.Sumw2()

    n = tree.Draw(
        "{}>>{}".format(expr, name),
        selection,
        "goff"
    )

    if n < 0:
        raise RuntimeError("TTree.Draw failed: " + name)

    if h.Integral() > 0:
        h.Scale(1.0 / h.Integral())

    h.SetDirectory(0)
    return h, n


print("Nomatch:", nomatch.GetEntries(), flush=True)
print(
    "Mixing ee:",
    mixing.GetEntries(mixing_selection),
    flush=True
)

ncols = 5
nrows = math.ceil(len(variables) / ncols)

canvas = ROOT.TCanvas(
    "c", "BDT inputs", 4500, 800 * nrows
)
canvas.Divide(ncols, nrows)

keep = []

for i, (name, config) in enumerate(variables.items()):

    expr_no, expr_mix, label, bins, xmin, xmax, selection = config

    selection_no = selection
    selection_mix = mixing_selection

    if selection:
        selection_mix += " && (" + selection + ")"

    h1, n1 = make_hist(
        nomatch, "nomatch_" + name,
        expr_no, bins, xmin, xmax, selection_no
    )

    h2, n2 = make_hist(
        mixing, "mixing_" + name,
        expr_mix, bins, xmin, xmax, selection_mix
    )

    h3, n3 = make_hist(
        mixing_new, "mixing_new_" + name,
        expr_mix, bins, xmin, xmax, selection_mix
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

    top.cd()

    h1.SetLineColor(ROOT.kRed + 1)
    h2.SetLineColor(ROOT.kGreen + 2)
    h1.SetLineWidth(1)
    h2.SetLineWidth(1)
    h3.SetLineColor(ROOT.kBlue + 1)
    h3.SetLineWidth(1)
    h3.SetLineStyle(2)

    h1.SetTitle(label)
    h1.SetMinimum(0)
    h1.SetMaximum(
        1.4 * max(
            h1.GetMaximum(),
            h2.GetMaximum(),
            h3.GetMaximum(),
            0.001
        )
    )

    h1.GetXaxis().SetLabelSize(0)

    h1.Draw("HIST")
    h2.Draw("HIST SAME")
    h3.Draw("HIST SAME")

    legend = ROOT.TLegend(0.32, 0.68, 0.96, 0.92)
    legend.SetBorderSize(0)

    legend.AddEntry(
        h1, "Nomatch (N={:,})".format(n1), "l"
    )
    legend.AddEntry(
        h2, "Old mixing (N={:,})".format(n2), "l"
    )
    legend.AddEntry(
        h3, "New mixing (N={:,})".format(n3), "l"
    )
    legend.Draw()

    bottom.cd()

    ratio = h1.Clone("ratio_" + name)
    ratio.SetDirectory(0)
    ratio.Divide(h2)
    ratio.SetLineColor(ROOT.kGreen + 2)
    ratio.SetMarkerColor(ROOT.kGreen + 2)

    ratio_new = h1.Clone("ratio_new_" + name)
    ratio_new.SetDirectory(0)
    ratio_new.Divide(h3)
    ratio_new.SetLineColor(ROOT.kBlue + 1)
    ratio_new.SetMarkerColor(ROOT.kBlue + 1)
    ratio_new.SetMarkerStyle(20)
    ratio_new.SetMarkerSize(0.3)

    ratio.SetTitle("")
    ratio.SetMinimum(0)
    ratio.SetMaximum(2)

    ratio.GetYaxis().SetTitle("Nomatch/Mix")
    ratio.GetYaxis().SetNdivisions(505)
    ratio.GetYaxis().SetTitleSize(0.10)
    ratio.GetYaxis().SetLabelSize(0.09)

    ratio.GetXaxis().SetTitle(label)
    ratio.GetXaxis().SetTitleSize(0.10)
    ratio.GetXaxis().SetLabelSize(0.09)

    ratio.Draw("E1")
    ratio_new.Draw("E1 SAME")

    unity = ROOT.TLine(xmin, 1, xmax, 1)
    unity.SetLineStyle(2)
    unity.SetLineColor(ROOT.kGray + 2)
    unity.Draw("SAME")

    keep.extend([
        h1, h2, h3, top, bottom, legend, ratio, ratio_new, unity
    ])

    print(
        "{}: Nomatch={:,}, Old mixing={:,}, New mixing={:,}".format(
            name, n1, n2, n3
        ),
        flush=True
    )


png = output + "/all_bdt_inputs_summary_ee_combined.png"
pdf = output + "/all_bdt_inputs_summary_ee_combined.pdf"

canvas.SaveAs(png)
canvas.SaveAs(pdf)

f1.Close()
f2.Close()
f3.Close()

destination = "/eos/user/p/peike/bdt_input_plots_2024El_combined"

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
        check=True
    )

print("Saved:", pdf, flush=True)
