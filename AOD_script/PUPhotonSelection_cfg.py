import FWCore.ParameterSet.Config as cms
from FWCore.ParameterSet.VarParsing import VarParsing

options = VarParsing("analysis")

options.register(
    "photonFile",
    "",
    VarParsing.multiplicity.singleton,
    VarParsing.varType.string,
    "Input photon ROOT file"
)

options.parseArguments()

process = cms.Process("PHOTONTRUTH")

process.maxEvents = cms.untracked.PSet(
    input=cms.untracked.int32(options.maxEvents)
)

process.source = cms.Source(
    "PoolSource",
    fileNames=cms.untracked.vstring(options.inputFiles)
)

process.options = cms.untracked.PSet(
    numberOfThreads=cms.untracked.uint32(1),
    numberOfStreams=cms.untracked.uint32(1),
    wantSummary=cms.untracked.bool(True)
)

process.TFileService = cms.Service(
    "TFileService",
    fileName=cms.string(options.outputFile)
)

process.photonTruth = cms.EDAnalyzer(
    "PUPhotonSelection",
    photonFile=cms.string(options.photonFile)
)

process.p = cms.Path(process.photonTruth)
