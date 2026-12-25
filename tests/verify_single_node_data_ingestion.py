#!/usr/bin/env python3
"""Synthetic-only tests for fail-closed sample-linked CSV ingestion."""
import csv,copy,hashlib,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from tools.validate_single_node_data_ingestion import DATASETS,build_report

def main():
  with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp); cfg={"schema_version":"TRIFLECT_SINGLE_NODE_DATA_INGESTION_V0_1","sample_id":"SYNTHETIC-ONLY","acquisition_batch_id":"BATCH-1","datasets":{}}
    columns={
      "snv_spectroscopy":[("x","frequency_offset_MHz","numeric","MHz",.001),("y","signal_counts","numeric","count",1),("u","signal_std_counts","uncertainty","count",1)],
      "cavity_resonance_sweep":[("d","displacement_nm","numeric","nm",1),("f","cavity_resonance_Hz","numeric","Hz",1),("u","frequency_std_Hz","uncertainty","Hz",1)],
      "spin_resolved_reflection":[("d","displacement_nm","numeric","nm",1),("p","probe_frequency_Hz","numeric","Hz",1),("c","cavity_resonance_Hz","numeric","Hz",1),("cu","cavity_resonance_std_Hz","uncertainty","Hz",1),("s","spin_state","text","label",1),("r","reflection_real","numeric","normalized_amplitude",1),("i","reflection_imag","numeric","normalized_amplitude",1),("u","amplitude_std","uncertainty","normalized_amplitude",1)],
      "motion_trace":[("t","time_s","numeric","s",1),("v","actuator_drive_V","numeric","V",1),("d","displacement_nm","numeric","nm",1),("u","displacement_std_nm","uncertainty","nm",1)],
      "process_tomography_counts":[("a","input_state","text","label",1),("b","measurement_basis","text","label",1),("c","detector_outcome","text","label",1),("n","counts","numeric","count",1),("t","integration_time_s","numeric","s",1)]}
    vals={"snv_spectroscopy":{"x":"1000","y":"100","u":"2"},"cavity_resonance_sweep":{"d":"1","f":"619000000000000","u":"1000"},"spin_resolved_reflection":{"d":"1","p":"619000000000000","c":"619000000000000","cu":"1000","s":"spin_0","r":".8","i":".1","u":".01"},"motion_trace":{"t":".1","v":".2","d":"3","u":".1"},"process_tomography_counts":{"a":"H","b":"Z","c":"0","n":"20","t":"1"}}
    for name in DATASETS:
      raw=root/(name+".csv"); row=vals[name]
      with raw.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(row)); w.writeheader(); w.writerow(row)
      maps={}
      for src,canonical,kind,unit,scale in columns[name]:
        maps[canonical]={"source_column":src,"source_unit":unit,"canonical_unit":unit,"scale":scale,"offset":0,"kind":kind}
      cfg["datasets"][name]={"source_path":raw.name,"source_sha256":hashlib.sha256(raw.read_bytes()).hexdigest(),"dataset_id":"ID-"+name,"sample_id":cfg["sample_id"],"acquired_utc":"2026-12-25T10:00:00Z","instrument_id":"SYNTHETIC","operator_id":"TEST","instrument_export_format":"CSV","calibration":{"status":"VERIFIED","calibration_id":"CAL-TEST","calibration_date":"2026-12-01","uncertainty_method":"synthetic"},"columns":maps}
    report=build_report(cfg,root,root/"stage")
    assert report["status"]=="PASS_QC_FOR_REVIEW",report["blockers"]
    assert report["dataset_count_validated"]==len(DATASETS)
    with (root/"stage/snv_spectroscopy.canonical.csv").open() as f: staged=next(csv.DictReader(f))
    assert float(staged["frequency_offset_MHz"])==1
    for mutate in (
      lambda c:c["datasets"]["motion_trace"].update(sample_id="OTHER"),
      lambda c:c["datasets"]["snv_spectroscopy"]["calibration"].update(status="UNVERIFIED"),
      lambda c:c["datasets"]["cavity_resonance_sweep"]["columns"]["frequency_std_Hz"].update(scale=0),
      lambda c:c["datasets"]["spin_resolved_reflection"].update(source_sha256="0"*64),
      lambda c:c["datasets"]["snv_spectroscopy"].update(acquired_utc="2026-12-25T10:00:00"),
      lambda c:c["datasets"]["snv_spectroscopy"].update(acquired_utc=None),
      lambda c:c["datasets"]["snv_spectroscopy"]["calibration"].update(calibration_date=None),
      lambda c:c["datasets"]["snv_spectroscopy"]["columns"].pop("signal_std_counts"),
      lambda c:c["datasets"]["motion_trace"]["columns"]["displacement_std_nm"].update(offset=1),
      lambda c:c["datasets"]["process_tomography_counts"]["columns"]["counts"].update(source_column="c")):
      bad=copy.deepcopy(cfg); mutate(bad)
      assert build_report(bad,root,root/"blocked",False)["status"]=="BLOCKED"
    duplicate=copy.deepcopy(cfg)
    duplicate["datasets"]["motion_trace"]["dataset_id"]=duplicate["datasets"]["snv_spectroscopy"]["dataset_id"]
    assert build_report(duplicate,root,root/"blocked",False)["status"]=="BLOCKED"
    fractional=copy.deepcopy(cfg)
    with (root/"process_tomography_counts.csv").open("w",newline="") as f:
      w=csv.DictWriter(f,fieldnames=["a","b","c","n","t"]); w.writeheader(); w.writerow({"a":"H","b":"Z","c":"0","n":"20.5","t":"1"})
    fractional["datasets"]["process_tomography_counts"]["source_sha256"]=hashlib.sha256((root/"process_tomography_counts.csv").read_bytes()).hexdigest()
    assert build_report(fractional,root,root/"blocked",False)["status"]=="BLOCKED"
    assert all(v is False for v in report["authorizations"].values())
  print("PASS: synthetic CSVs stage canonical outputs with explicit unit conversion.")
  print("PASS: sample mismatch, calibration gaps, bad timestamps, incomplete column contract, invalid uncertainty mapping, duplicate IDs, hash mismatch and non-integer counts block.")
  print("NOTE: all positive fixtures are synthetic; no physical TRIFLECT measurement is asserted.")
  return 0
if __name__=="__main__": raise SystemExit(main())
