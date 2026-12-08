#include <memory>
#include <iostream>
#include <unordered_map>
#include <functional>
#include <cstdint>
#include <cmath>
#include <limits>
#include <stdexcept>

#include "FWCore/Framework/interface/one/EDAnalyzer.h"
#include "FWCore/Framework/interface/Event.h"
#include "FWCore/Framework/interface/MakerMacros.h"
#include "FWCore/ParameterSet/interface/ParameterSet.h"
#include "FWCore/ServiceRegistry/interface/Service.h"
#include "FWCore/Utilities/interface/InputTag.h"

#include "CommonTools/UtilAlgos/interface/TFileService.h"
#include "DataFormats/PatCandidates/interface/PackedGenParticle.h"

#include "TFile.h"
#include "TTree.h"
#include "TLeaf.h"
#include "TLorentzVector.h"


struct EventKey {
    uint32_t run;
    uint32_t lumi;
    uint64_t event;

    bool operator==(const EventKey& other) const {
        return run == other.run &&
               lumi == other.lumi &&
               event == other.event;
    }
};


struct EventKeyHash {
    std::size_t operator()(const EventKey& k) const {

        std::size_t h = std::hash<uint64_t>{}(k.event);

        h ^= std::hash<uint32_t>{}(k.run)
             + 0x9e3779b9 + (h << 6) + (h >> 2);

        h ^= std::hash<uint32_t>{}(k.lumi)
             + 0x9e3779b9 + (h << 6) + (h >> 2);

        return h;
    }
};


struct PhotonInfo {

    double pt;
    double eta;
    double phi;

    float energyErr;
    float idmva;
    float mllg;

    float w_lumi;
    float w_photon;
    float w_fakephoton;
    float w_phshape;
    float w_pu;

    float met;
    float met_phi;
    float met_calo;
    float met_tru;

    int npv;
    int njet;
    int photon_index;
    int nbdfm;
};


class PUPhotonSelection :
    public edm::one::EDAnalyzer<edm::one::SharedResources> {

public:

    explicit PUPhotonSelection(
        const edm::ParameterSet& config);

private:

    void beginJob() override;

    void analyze(
        const edm::Event&,
        const edm::EventSetup&) override;

    void endJob() override;

    std::string photonFile_;

    edm::EDGetTokenT<
        std::vector<pat::PackedGenParticle>
    > genToken_;

    std::unordered_map<
        EventKey,
        PhotonInfo,
        EventKeyHash
    > photonMap_;

    TTree* tree_ = nullptr;

    uint64_t nProcessed_ = 0;
    uint64_t nMatched_ = 0;
    uint64_t nSelected_ = 0;

    Long64_t event_id_;
    UInt_t run_;
    UInt_t lumiblock_;

    Int_t npv_;
    Int_t njet_;
    Int_t ph_index_;
    Int_t nbdfm_;

    Float_t w_lumi_;
    Float_t w_photon_;
    Float_t w_fakephoton_;
    Float_t w_phshape_;
    Float_t w_pu_;

    Float_t photon_pt_;
    Float_t photon_eta_;
    Float_t photon_phi_;
    Float_t photon_energyErr_;
    Float_t photon_idmva_;

    Float_t mllg_;

    Float_t met_;
    Float_t met_phi_;
    Float_t met_calo_;
    Float_t met_tru_;
};


PUPhotonSelection::PUPhotonSelection(
    const edm::ParameterSet& config)
    :
    photonFile_(
        config.getParameter<std::string>("photonFile")
    ),
    genToken_(
        consumes<std::vector<pat::PackedGenParticle>>(
            edm::InputTag("packedGenParticles")
        )
    )
{
    usesResource("TFileService");

    edm::Service<TFileService> fs;

    tree_ = fs->make<TTree>("tree", "tree");

    tree_->Branch("photon_event", &event_id_, "photon_event/L");
    tree_->Branch("run", &run_, "run/i");
    tree_->Branch("lumiblock", &lumiblock_, "lumiblock/i");

    tree_->Branch("npv", &npv_, "npv/I");
    tree_->Branch("njet", &njet_, "njet/I");
    tree_->Branch("ph_index", &ph_index_, "ph_index/I");

    tree_->Branch("w_lumi", &w_lumi_, "w_lumi/F");
    tree_->Branch("w_photon", &w_photon_, "w_photon/F");
    tree_->Branch("w_phshape", &w_phshape_, "w_phshape/F");
    tree_->Branch("w_fakephoton", &w_fakephoton_, "w_fakephoton/F");
    tree_->Branch("w_pu", &w_pu_, "w_pu/F");

    tree_->Branch("photon_pt", &photon_pt_, "photon_pt/F");
    tree_->Branch("photon_eta", &photon_eta_, "photon_eta/F");
    tree_->Branch("photon_phi", &photon_phi_, "photon_phi/F");
    tree_->Branch("photon_energyErr", &photon_energyErr_, "photon_energyErr/F");
    tree_->Branch("photon_idmva", &photon_idmva_, "photon_idmva/F");

    tree_->Branch("photon_index", &ph_index_, "photon_index/I");
    tree_->Branch("llphoton_m", &mllg_, "llphoton_m/F");

    tree_->Branch("met", &met_, "met/F");
    tree_->Branch("met_phi", &met_phi_, "met_phi/F");
    tree_->Branch("met_calo", &met_calo_, "met_calo/F");
    tree_->Branch("met_tru", &met_tru_, "met_tru/F");

    tree_->Branch("ph_nbdfm", &nbdfm_, "ph_nbdfm/I");
}


void PUPhotonSelection::beginJob()
{
    std::unique_ptr<TFile> file(
        TFile::Open(photonFile_.c_str(), "READ")
    );

    if (!file || file->IsZombie()) {
        throw std::runtime_error(
            "Cannot open photon ROOT file: " + photonFile_
        );
    }

    if (file->TestBit(TFile::kRecovered)) {
        throw std::runtime_error("Recovered photon ROOT file");
    }

    auto t = dynamic_cast<TTree*>(file->Get("tree"));

    if (!t) {
        throw std::runtime_error("Missing input photon tree");
    }

    t->SetBranchStatus("*", 0);

    auto leaf = [&](const char* name) -> TLeaf* {

        auto l = t->GetLeaf(name);

        if (!l) {
            throw std::runtime_error(
                std::string("Missing leaf: ") + name
            );
        }

        t->SetBranchStatus(
            l->GetBranch()->GetName(), 1
        );

        return l;
    };

    auto event = leaf("event");
    auto run   = leaf("run");
    auto lumi  = leaf("lumiblock");

    auto pt        = leaf("photon_pt");
    auto eta       = leaf("photon_eta");
    auto phi       = leaf("photon_phi");
    auto energyErr = leaf("photon_energyErr");
    auto idmva     = leaf("photon_idmva");
    auto mllg      = leaf("mllg");

    auto wlumi       = leaf("w_lumi");
    auto wphoton     = leaf("w_photon");
    auto wfakephoton = leaf("w_fakephoton");
    auto wphshape    = leaf("w_phshape");
    auto wpu         = leaf("w_pu");

    auto met     = leaf("met");
    auto metphi  = leaf("met_phi");
    auto metcalo = leaf("met_calo");
    auto mettru  = leaf("met_tru");

    auto npv   = leaf("npv");
    auto njet  = leaf("njet");
    auto index = leaf("photon_index");
    auto nbdfm = leaf("ph_nbdfm");

    const auto nEntries = t->GetEntries();

    photonMap_.reserve(nEntries);

    std::cout << "Building photon hash map..." << std::endl;

    for (Long64_t i = 0; i < nEntries; ++i) {

        if (t->GetEntry(i) <= 0) {
            throw std::runtime_error(
                "Failed to read photon entry"
            );
        }

        EventKey key {
            static_cast<uint32_t>(run->GetValueLong64()),
            static_cast<uint32_t>(lumi->GetValueLong64()),
            static_cast<uint64_t>(event->GetValueLong64())
        };

        PhotonInfo p{};

        p.pt  = pt->GetValue();
        p.eta = eta->GetValue();
        p.phi = phi->GetValue();

        p.energyErr = energyErr->GetValue();
        p.idmva     = idmva->GetValue();
        p.mllg      = mllg->GetValue();

        p.w_lumi       = wlumi->GetValue();
        p.w_photon     = wphoton->GetValue();
        p.w_fakephoton = wfakephoton->GetValue();
        p.w_phshape    = wphshape->GetValue();
        p.w_pu         = wpu->GetValue();

        p.met      = met->GetValue();
        p.met_phi  = metphi->GetValue();
        p.met_calo = metcalo->GetValue();
        p.met_tru  = mettru->GetValue();

        p.npv          = npv->GetValueLong64();
        p.njet         = njet->GetValueLong64();
        p.photon_index = index->GetValueLong64();
        p.nbdfm        = nbdfm->GetValueLong64();

        // Preserve the first matching photon entry.
        photonMap_.emplace(key, p);
    }

    std::cout << "Photon entries: "
              << nEntries << std::endl;

    std::cout << "Unique event IDs: "
              << photonMap_.size() << std::endl;

    std::cout << "Duplicate event IDs: "
              << nEntries - photonMap_.size()
              << std::endl;

    file->Close();

    std::cout << "Photon hash map ready" << std::endl;
}


void PUPhotonSelection::analyze(
    const edm::Event& event,
    const edm::EventSetup&)
{
    ++nProcessed_;

    EventKey key {
        event.id().run(),
        event.id().luminosityBlock(),
        event.id().event()
    };

    const auto it = photonMap_.find(key);

    // Skip unmatched events without reading GenParticles.
    if (it == photonMap_.end()) {
        return;
    }

    ++nMatched_;

    const PhotonInfo& p = it->second;

    const auto& particles = event.get(genToken_);

    TLorentzVector picoPh;

    picoPh.SetPtEtaPhiM(
        p.pt, p.eta, p.phi, 0.
    );

    double mindR = 999.;

    int truthPDG = 0;

    double maxPhotonPt = -1.;
    double maxParticlePt = -1.;

    int maxParticlePDG = 0;

    bool hasStableParticle = false;

    for (const auto& part : particles) {

        if (part.status() != 1) {
            continue;
        }

        hasStableParticle = true;

        TLorentzVector gen;

        gen.SetPtEtaPhiM(
            part.pt(),
            part.eta(),
            part.phi(),
            part.mass()
        );

        const double dr = gen.DeltaR(picoPh);

        const int pdg = std::abs(part.pdgId());

        if (dr < mindR) {
            mindR = dr;
            truthPDG = pdg;
        }

        if (dr < 0.1) {

            if (part.pt() > maxParticlePt) {
                maxParticlePt = part.pt();
                maxParticlePDG = pdg;
            }

            if (part.pdgId() == 22 &&
                part.pt() > maxPhotonPt) {

                maxPhotonPt = part.pt();
            }
        }
    }

    if (!hasStableParticle || mindR == 999.) {
        throw std::runtime_error(
            "No valid stable GenParticle in matched event"
        );
    }

    double genPt = -1.;

    if (truthPDG == 22 && mindR < 0.1) {

        genPt = maxPhotonPt;

    } else if (truthPDG != 22 && mindR < 0.1) {

        genPt = maxParticlePt;
        truthPDG = maxParticlePDG;
    }

    // Original Python no-match photon selection.
    const bool selected =
        mindR > 0.1 ||
        (truthPDG == 22 && genPt < 5.);

    if (!selected) {
        return;
    }

    ++nSelected_;

    event_id_  = key.event;
    run_       = key.run;
    lumiblock_ = key.lumi;

    npv_      = p.npv;
    njet_     = p.njet;
    ph_index_ = p.photon_index;
    nbdfm_    = p.nbdfm;

    photon_pt_        = picoPh.Pt();
    photon_eta_       = picoPh.Eta();
    photon_phi_       = picoPh.Phi();
    photon_energyErr_ = p.energyErr;
    photon_idmva_     = p.idmva;

    mllg_ = p.mllg;

    w_lumi_       = p.w_lumi;
    w_photon_     = p.w_photon;
    w_fakephoton_ = p.w_fakephoton;
    w_phshape_    = p.w_phshape;
    w_pu_         = p.w_pu;

    met_      = p.met;
    met_phi_  = p.met_phi;
    met_calo_ = p.met_calo;
    met_tru_  = p.met_tru;

    tree_->Fill();
}


void PUPhotonSelection::endJob()
{
    std::cout << "\n========== Summary ==========\n";

    std::cout << "Processed events: "
              << nProcessed_ << std::endl;

    std::cout << "Matched events: "
              << nMatched_ << std::endl;

    std::cout << "Selected events: "
              << nSelected_ << std::endl;

    std::cout << "Output entries: "
              << tree_->GetEntries() << std::endl;
}


DEFINE_FWK_MODULE(PUPhotonSelection);
