#!/usr/bin/env python3
"""Synthetic-only tests for the sample-custody and calibration handoff gate."""
from __future__ import annotations
import copy
import csv
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from tools.validate_single_node_measurement_handoff import DATASETS, validate_handoff


def sha(path:Path)->str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main()->int:
  with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    sample_id="SYNTHETIC-HANDOFF-ONLY"
    specs={
      "snv_spectroscopy":[("x","frequency_offset_MHz","numeric","MHz",.001),("y","signal_counts","numeric","count",1),("u","signal_std_counts","uncertainty","count",1)],
      "cavity_resonance_sweep":[("d","displacement_nm","numeric","nm",1),("f","cavity_resonance_Hz","numeric","Hz",1),("u","frequency_std_Hz","uncertainty","Hz",1)],
      "spin_resolved_reflection":[("d","displacement_nm","numeric","nm",1),("p","probe_frequency_Hz","numeric","Hz",1),("c","cavity_resonance_Hz","numeric","Hz",1),("cu","cavity_resonance_std_Hz","uncertainty","Hz",1),("s","spin_state","text","label",1),("r","reflection_real","numeric","normalized_amplitude",1),("i","reflection_imag","numeric","normalized_amplitude",1),("u","amplitude_std","uncertainty","normalized_amplitude",1)],
      "motion_trace":[("t","time_s","numeric","s",1),("v","actuator_drive_V","numeric","V",1),("d","displacement_nm","numeric","nm",1),("u","displacement_std_nm","uncertainty","nm",1)],
      "process_tomography_counts":[("a","input_state","text","label",1),("b","measurement_basis","text","label",1),("c","detector_outcome","text","label",1),("n","counts","numeric","count",1),("t","integration_time_s","numeric","s",1)]
    }
    values={
      "snv_spectroscopy":{"x":"1000","y":"100","u":"2"},
      "cavity_resonance_sweep":{"d":"1","f":"619000000000000","u":"1000"},
      "spin_resolved_reflection":{"d":"1","p":"619000000000000","c":"619000000000000","cu":"1000","s":"spin_0","r":".8","i":".1","u":".01"},
      "motion_trace":{"t":".1","v":".2","d":"3","u":".1"},
      "process_tomography_counts":{"a":"H","b":"Z","c":"0","n":"20","t":"1"}
    }
    ingestion={"schema_version":"TRIFLECT_SINGLE_NODE_DATA_INGESTION_V0_1","status":"INCOMPLETE_NOT_AUTHORIZED",
      "sample_id":sample_id,"acquisition_batch_id":"BATCH-SYNTHETIC","datasets":{}}
    handoff={"schema_version":"TRIFLECT_SINGLE_NODE_MEASUREMENT_HANDOFF_V0_1","status":"READY_FOR_REVIEW",
      "sample_id":sample_id,"sample_custody_record_path":"sample_custody.json","sample_custody_record_sha256":None,
      "ingestion_manifest_path":"ingestion.json","ingestion_manifest_sha256":None,"datasets":{}}

    for name in DATASETS:
      raw=root/(name+".csv")
      with raw.open("w",newline="",encoding="utf-8") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(values[name])); writer.writeheader(); writer.writerow(values[name])
      mapping={}
      for src,canonical,kind,unit,scale in specs[name]:
        mapping[canonical]={"source_column":src,"source_unit":unit,"canonical_unit":unit,
          "scale":scale,"offset":0,"kind":kind}
      cal_path=root/("calibration-"+name+".json")
      cal_id="CAL-"+name
      cal_path.write_text(json.dumps({"calibration_id":cal_id,"evidence":"synthetic test fixture"}),encoding="utf-8")
      ingestion["datasets"][name]={
        "source_path":raw.name,"source_sha256":sha(raw),"dataset_id":"DS-"+name,"sample_id":sample_id,
        "acquired_utc":"2026-12-25T10:00:00Z","instrument_id":"FACILITY-INSTRUMENT-"+name,
        "operator_id":"PSEUDONYMOUS-OPERATOR-01","instrument_export_format":"CSV",
        "calibration":{"status":"VERIFIED","calibration_id":cal_id,"calibration_date":"2026-12-01",
          "uncertainty_method":"synthetic fixture"},
        "columns":mapping
      }
      handoff["datasets"][name]={
        "instrument_model":"SYNTHETIC-MODEL","instrument_serial_id":"SYNTHETIC-SERIAL-"+name,
        "acquisition_software_version":"synthetic-1.0","calibration_id":cal_id,
        "calibration_record_path":cal_path.name,"calibration_record_sha256":sha(cal_path)
      }

    custody={
      "schema_version":"TRIFLECT_SAMPLE_CUSTODY_RECORD_V0_1","sample_id":sample_id,
      "wafer_or_chip_id":"SYNTHETIC-CHIP-01","process_revision":"SYNTHETIC-REV-0",
      "custody_events":[{"timestamp_utc":"2026-12-01T10:00:00Z","event_code":"REGISTERED",
        "from_role":"SYNTHETIC-FAB","to_role":"SYNTHETIC-CUSTODIAN","record_reference":"TEST-RECORD-01"}]
    }
    custody_path=root/"sample_custody.json"
    custody_path.write_text(json.dumps(custody),encoding="utf-8")
    handoff["sample_custody_record_sha256"]=sha(custody_path)
    ingestion_path=root/"ingestion.json"
    ingestion_path.write_text(json.dumps(ingestion),encoding="utf-8")
    handoff["ingestion_manifest_sha256"]=sha(ingestion_path)

    original_hashes={name:sha(root/(name+".csv")) for name in DATASETS}
    report=validate_handoff(handoff,root)
    assert report["status"]=="PASS_HANDOFF_FOR_INDEPENDENT_REVIEW",report
    assert report["dataset_count_validated"]==5
    assert all(flag is False for flag in report["authorizations"].values())
    assert original_hashes=={name:sha(root/(name+".csv")) for name in DATASETS}

    bad=copy.deepcopy(handoff); bad["sample_id"]="OTHER-SAMPLE"
    assert validate_handoff(bad,root)["status"]=="BLOCKED"
    bad=copy.deepcopy(handoff); bad["sample_custody_record_sha256"]="0"*64
    assert validate_handoff(bad,root)["status"]=="BLOCKED"
    bad=copy.deepcopy(handoff); bad["datasets"]["snv_spectroscopy"]["calibration_record_sha256"]="0"*64
    assert validate_handoff(bad,root)["status"]=="BLOCKED"
    bad=copy.deepcopy(handoff); bad["datasets"]["motion_trace"]["instrument_serial_id"]=""
    assert validate_handoff(bad,root)["status"]=="BLOCKED"
    bad=copy.deepcopy(handoff); bad["datasets"]["process_tomography_counts"]["calibration_id"]="WRONG-CAL-ID"
    assert validate_handoff(bad,root)["status"]=="BLOCKED"
    bad=copy.deepcopy(handoff); bad["status"]="INCOMPLETE_NOT_AUTHORIZED"
    assert validate_handoff(bad,root)["status"]=="BLOCKED"

    future_cal=copy.deepcopy(ingestion)
    future_cal["datasets"]["cavity_resonance_sweep"]["calibration"]["calibration_date"]="2027-01-01"
    future_path=root/"future-calibration.json"; future_path.write_text(json.dumps(future_cal),encoding="utf-8")
    bad=copy.deepcopy(handoff)
    bad["ingestion_manifest_path"]=future_path.name; bad["ingestion_manifest_sha256"]=sha(future_path)
    assert validate_handoff(bad,root)["status"]=="BLOCKED"

    shared_raw=root/"shared-raw.csv"
    with shared_raw.open("w",newline="",encoding="utf-8") as stream:
      writer=csv.DictWriter(stream,fieldnames=["x","y","u","t","v","d"])
      writer.writeheader(); writer.writerow({"x":"1000","y":"100","u":"2","t":".1","v":".2","d":"3"})
    duplicate=copy.deepcopy(ingestion)
    for dataset in ("snv_spectroscopy","motion_trace"):
      duplicate["datasets"][dataset]["source_path"]=shared_raw.name
      duplicate["datasets"][dataset]["source_sha256"]=sha(shared_raw)
    duplicate_path=root/"duplicate-raw.json"; duplicate_path.write_text(json.dumps(duplicate),encoding="utf-8")
    bad=copy.deepcopy(handoff)
    bad["ingestion_manifest_path"]=duplicate_path.name; bad["ingestion_manifest_sha256"]=sha(duplicate_path)
    assert validate_handoff(bad,root)["status"]=="BLOCKED"

  print("PASS: complete synthetic provenance envelope links custody, ingestion and calibration hashes.")
  print("PASS: sample mismatch, bad hashes, missing instrument metadata, calibration-ID mismatch, future calibration dates and reused raw files block.")
  print("PASS: raw synthetic CSV hashes remain unchanged; no approval or readiness authorization is emitted.")
  print("NOTE: positive fixtures are synthetic only and are not TRIFLECT measurements.")
  return 0

if __name__=="__main__": raise SystemExit(main())
