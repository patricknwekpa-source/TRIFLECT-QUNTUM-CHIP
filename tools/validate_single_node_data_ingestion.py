#!/usr/bin/env python3
"""Fail-closed CSV ingestion preflight; raw files remain immutable."""
from __future__ import annotations
import argparse, csv, hashlib, json, math, re
from datetime import date, datetime
from pathlib import Path
from typing import Any

ROOT=Path(__file__).resolve().parents[1]
DEFAULT_CONFIG=ROOT/"config/single_node_data_ingestion_v0_1.json"
DATASETS=("snv_spectroscopy","cavity_resonance_sweep","spin_resolved_reflection","motion_trace","process_tomography_counts")
DATASET_SCHEMA={
 "snv_spectroscopy":{"frequency_offset_MHz":("numeric","MHz"),"signal_counts":("numeric","count"),"signal_std_counts":("uncertainty","count")},
 "cavity_resonance_sweep":{"displacement_nm":("numeric","nm"),"cavity_resonance_Hz":("numeric","Hz"),"frequency_std_Hz":("uncertainty","Hz")},
 "spin_resolved_reflection":{"displacement_nm":("numeric","nm"),"probe_frequency_Hz":("numeric","Hz"),"cavity_resonance_Hz":("numeric","Hz"),"cavity_resonance_std_Hz":("uncertainty","Hz"),"spin_state":("text","label"),"reflection_real":("numeric","normalized_amplitude"),"reflection_imag":("numeric","normalized_amplitude"),"amplitude_std":("uncertainty","normalized_amplitude")},
 "motion_trace":{"time_s":("numeric","s"),"actuator_drive_V":("numeric","V"),"displacement_nm":("numeric","nm"),"displacement_std_nm":("uncertainty","nm")},
 "process_tomography_counts":{"input_state":("text","label"),"measurement_basis":("text","label"),"detector_outcome":("text","label"),"counts":("numeric","count"),"integration_time_s":("numeric","s")}
}
SHA=re.compile(r"^[0-9a-f]{64}$")

class IngestionError(ValueError): pass

def digest(path: Path)->str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""): h.update(chunk)
    return h.hexdigest()

def safe_path(root:Path,value:Any,label:str)->Path:
    if not isinstance(value,str) or not value.strip(): raise IngestionError(label+" is required")
    rel=Path(value)
    if rel.is_absolute() or ".." in rel.parts: raise IngestionError(label+" must be repository-relative")
    target=(root/rel).resolve()
    if target!=root.resolve() and root.resolve() not in target.parents: raise IngestionError(label+" escapes evidence root")
    return target

def validate_dataset(name:str,rec:Any,sample:str,root:Path):
    if not isinstance(rec,dict): raise IngestionError("datasets."+name+" is required")
    for key in ("dataset_id","sample_id","instrument_id","operator_id"):
        if not isinstance(rec.get(key),str) or not rec[key].strip(): raise IngestionError(name+"."+key+" is required")
    if rec["sample_id"]!=sample: raise IngestionError(name+" sample_id mismatch")
    if rec.get("instrument_export_format")!="CSV": raise IngestionError(name+" supports CSV only; use a reviewed adapter")
    stamp=rec.get("acquired_utc")
    if not isinstance(stamp,str) or not stamp.strip(): raise IngestionError(name+" acquired_utc is required")
    try: dt=datetime.fromisoformat(stamp.replace("Z","+00:00"))
    except ValueError as e: raise IngestionError(name+" acquired_utc must be ISO-8601") from e
    if dt.tzinfo is None or dt.utcoffset() is None: raise IngestionError(name+" acquired_utc needs timezone")
    cal=rec.get("calibration")
    if not isinstance(cal,dict) or cal.get("status")!="VERIFIED": raise IngestionError(name+" calibration status must be VERIFIED")
    for key in ("calibration_id","uncertainty_method"):
        if not isinstance(cal.get(key),str) or not cal[key].strip(): raise IngestionError(name+" calibration "+key+" is required")
    calibration_date=cal.get("calibration_date")
    if not isinstance(calibration_date,str) or not calibration_date.strip():
        raise IngestionError(name+" calibration_date is required")
    try: date.fromisoformat(calibration_date)
    except ValueError as e: raise IngestionError(name+" calibration_date must be YYYY-MM-DD") from e
    source=safe_path(root,rec.get("source_path"),name+" source_path")
    if not source.is_file(): raise IngestionError(name+" source file missing")
    actual=digest(source); declared=rec.get("source_sha256")
    if not isinstance(declared,str) or not SHA.fullmatch(declared.lower()) or declared.lower()!=actual:
        raise IngestionError(name+" source SHA-256 mismatch or invalid")
    try:
        with source.open(newline="",encoding="utf-8-sig") as f:
            reader=csv.DictReader(f); fields=reader.fieldnames or []
            if not fields or len(fields)!=len(set(fields)) or any(not isinstance(x,str) or not x.strip() for x in fields):
                raise IngestionError(name+" CSV header is empty, duplicated or blank")
            raw=list(reader)
    except UnicodeDecodeError as e: raise IngestionError(name+" CSV must be UTF-8") from e
    if not raw: raise IngestionError(name+" CSV has no data rows")
    columns=rec.get("columns")
    expected=DATASET_SCHEMA[name]
    if not isinstance(columns,dict) or set(columns)!=set(expected):
        missing=sorted(set(expected)-(set(columns) if isinstance(columns,dict) else set()))
        extra=sorted((set(columns) if isinstance(columns,dict) else set())-set(expected))
        raise IngestionError(name+" column contract mismatch; missing="+",".join(missing)+" extra="+",".join(extra))
    mappings=[]; used=set()
    for canonical,spec in columns.items():
        if not isinstance(spec,dict): raise IngestionError(name+" invalid mapping for "+canonical)
        src,kind=spec.get("source_column"),spec.get("kind")
        if not isinstance(src,str) or src not in fields: raise IngestionError(name+" missing source column "+str(src))
        if src in used: raise IngestionError(name+" source column mapped more than once: "+src)
        used.add(src)
        expected_kind,expected_unit=expected[canonical]
        if kind!=expected_kind: raise IngestionError(name+"."+canonical+" kind must be "+expected_kind)
        if spec.get("canonical_unit")!=expected_unit:
            raise IngestionError(name+"."+canonical+" canonical_unit must be "+expected_unit)
        if not isinstance(spec.get("source_unit"),str) or not spec["source_unit"].strip():
            raise IngestionError(name+"."+canonical+" source_unit is required")
        scale,offset=spec.get("scale"),spec.get("offset",0)
        if kind=="text":
            if scale!=1 or offset!=0: raise IngestionError(name+" text columns require scale=1 and offset=0")
        elif isinstance(scale,bool) or not isinstance(scale,(int,float)) or not math.isfinite(scale) or scale<=0 or isinstance(offset,bool) or not isinstance(offset,(int,float)) or not math.isfinite(offset):
            raise IngestionError(name+" scale must be positive and offset finite for "+canonical)
        if kind=="uncertainty" and offset!=0:
            raise IngestionError(name+" uncertainty mappings must use offset=0")
        mappings.append((canonical,src,kind,float(scale) if kind!="text" else 1,float(offset) if kind!="text" else 0,spec["canonical_unit"]))
    output=[]
    for line,row in enumerate(raw,2):
        if None in row: raise IngestionError(name+" line "+str(line)+" has extra fields")
        converted={}
        for canonical,src,kind,scale,offset,unit in mappings:
            value=(row.get(src) or "").strip()
            if not value: raise IngestionError(name+" line "+str(line)+" missing "+src)
            if kind=="text": converted[canonical]=value; continue
            try: number=float(value)
            except ValueError as e: raise IngestionError(name+" line "+str(line)+" non-numeric "+src) from e
            number=number*scale+offset
            if not math.isfinite(number): raise IngestionError(name+" line "+str(line)+" non-finite "+canonical)
            if kind=="uncertainty" and number<=0: raise IngestionError(name+" line "+str(line)+" uncertainty must be positive: "+canonical)
            if canonical=="counts" and (number<0 or not number.is_integer()): raise IngestionError(name+" counts must be non-negative integers")
            if canonical=="integration_time_s" and number<=0: raise IngestionError(name+" integration time must be positive")
            converted[canonical]=format(number,".17g")
        output.append(converted)
    return output,{"dataset_id":rec["dataset_id"],"sample_id":sample,"source_path":rec["source_path"],"source_sha256":actual,
                   "row_count":len(output),"instrument_id":rec["instrument_id"],"operator_id":rec["operator_id"],
                   "acquired_utc":stamp,"calibration":cal,
                   "canonical_columns":[{"name":m[0],"source_column":m[1],"source_unit":columns[m[0]]["source_unit"],
                                         "canonical_unit":m[5],"scale":m[3],"offset":m[4]} for m in mappings]}

def build_report(config:dict,root:Path,outdir:Path,write=True):
    errors=[]
    if config.get("schema_version")!="TRIFLECT_SINGLE_NODE_DATA_INGESTION_V0_1": errors.append("unexpected schema_version")
    sample=config.get("sample_id"); batch=config.get("acquisition_batch_id")
    if not isinstance(sample,str) or not sample.strip(): errors.append("sample_id required")
    if not isinstance(batch,str) or not batch.strip(): errors.append("acquisition_batch_id required")
    records=config.get("datasets",{})
    if not isinstance(records,dict): records={}; errors.append("datasets must be object")
    if set(records)-set(DATASETS): errors.append("unknown dataset names")
    staged={}; meta={}
    seen_ids={}
    for name in DATASETS:
        try:
            staged[name],meta[name]=validate_dataset(name,records.get(name),sample or "",root)
            dataset_id=meta[name]["dataset_id"]
            if dataset_id in seen_ids:
                errors.append("dataset_id "+dataset_id+" is reused by "+seen_ids[dataset_id]+" and "+name)
            else:
                seen_ids[dataset_id]=name
        except (IngestionError,OSError) as e: errors.append(str(e))
    if not errors and write:
        outdir.mkdir(parents=True,exist_ok=True)
        for name,rows in staged.items():
            dest=outdir/(name+".canonical.csv")
            with dest.open("w",newline="",encoding="utf-8") as f:
                writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
            meta[name]["canonical_output_path"]=str(dest); meta[name]["canonical_output_sha256"]=digest(dest)
    return {"schema_version":"TRIFLECT_SINGLE_NODE_DATA_INGESTION_REPORT_V0_1",
      "status":"PASS_QC_FOR_REVIEW" if not errors else "BLOCKED","sample_id":sample,
      "acquisition_batch_id":batch,"dataset_count_validated":len(meta),"datasets":meta,"blockers":errors,
      "authorizations":{"measurement_approved":False,"evidence_status_promoted":False,"analysis_or_solver_authorized":False,
      "fabrication_authorized":False,"two_node_entanglement_claim_authorized":False},
      "limitations":["CSV-only v0.1; native formats need reviewed adapters.","Unit conversions are explicit; no unit inference.",
      "Calibration status is declared, not independently authenticated.","PASS_QC_FOR_REVIEW is not measurement sign-off or experimental readiness."]}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--config",type=Path,default=DEFAULT_CONFIG)
    p.add_argument("--evidence-root",type=Path,default=ROOT); p.add_argument("--output-dir",type=Path,default=ROOT/"build/single_node_ingestion")
    p.add_argument("--report",type=Path,default=ROOT/"build/single_node_ingestion/report.json"); p.add_argument("--expect-blocked",action="store_true")
    a=p.parse_args()
    try:
        config=json.loads(a.config.read_text(encoding="utf-8"))
        if not isinstance(config,dict): raise IngestionError("config must contain a JSON object")
        report=build_report(config,a.evidence_root.resolve(),a.output_dir.resolve(),not a.expect_blocked)
    except (OSError,json.JSONDecodeError,IngestionError) as e:
        report={"status":"BLOCKED","blockers":[str(e)],"authorizations":{"measurement_approved":False,"evidence_status_promoted":False,
        "analysis_or_solver_authorized":False,"fabrication_authorized":False,"two_node_entanglement_claim_authorized":False}}
    a.report.parent.mkdir(parents=True,exist_ok=True); a.report.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":report["status"],"dataset_count_validated":report.get("dataset_count_validated",0),"blocker_count":len(report.get("blockers",[]))},indent=2))
    if a.expect_blocked:
        if report["status"]!="BLOCKED": raise SystemExit("Incomplete template unexpectedly passed")
        print("PASS: blank ingestion template remains fail-closed"); return 0
    return 0 if report["status"]=="PASS_QC_FOR_REVIEW" else 2
if __name__=="__main__": raise SystemExit(main())
