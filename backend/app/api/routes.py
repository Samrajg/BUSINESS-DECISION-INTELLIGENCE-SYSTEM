import time
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agents.graph import investigation_graph
from app.analytics.profiler import load_dataframe, profile_dataset
from app.config import UPLOAD_DIR, settings
from app.db.database import get_db
from app.db.models import DatasetRecord, DecisionHistoryRecord, InvestigationRecord

router = APIRouter(prefix="/api")


class InvestigationRequest(BaseModel):
    objective: str
    constraints: str = ""
    industry: str = "Retail / E-Commerce"
    dataset_ids: list[str] | None = None


class DecisionApprovalRequest(BaseModel):
    investigation_id: str
    selected_strategy: str
    expected_outcome: str = ""


class DecisionFeedbackRequest(BaseModel):
    actual_outcome: str
    impact_score: float
    feedback_notes: str = ""


@router.get("/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.app_name,
        "local_model": settings.ollama_model,
        "ollama_url": settings.ollama_base_url,
    }


@router.post("/datasets/upload")
async def upload_dataset(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename")
    ext = Path(file.filename).suffix.lower()
    if ext not in {".csv", ".xlsx", ".xls"}:
        raise HTTPException(status_code=400, detail="Only CSV and Excel (.xlsx/.xls) files are supported")

    dataset_id = str(uuid.uuid4())[:8]
    save_path = UPLOAD_DIR / f"{dataset_id}_{file.filename}"
    content = await file.read()
    save_path.write_bytes(content)

    df = load_dataframe(save_path)
    profile = profile_dataset(df, file.filename)

    record = DatasetRecord(
        id=dataset_id,
        filename=file.filename,
        domain=profile["domain"],
        file_path=str(save_path),
        row_count=profile["row_count"],
        column_count=profile["column_count"],
        profile_json=profile,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "id": record.id,
        "filename": record.filename,
        "domain": record.domain,
        "row_count": record.row_count,
        "column_count": record.column_count,
        "profile": record.profile_json,
    }


@router.get("/datasets")
def list_datasets(db: Session = Depends(get_db)):
    records = db.query(DatasetRecord).order_by(DatasetRecord.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "filename": r.filename,
            "domain": r.domain,
            "row_count": r.row_count,
            "column_count": r.column_count,
            "profile": r.profile_json,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in records
    ]


@router.post("/investigations/run")
def run_investigation(req: InvestigationRequest, db: Session = Depends(get_db)):
    query = db.query(DatasetRecord)
    if req.dataset_ids:
        query = query.filter(DatasetRecord.id.in_(req.dataset_ids))
    datasets = query.all()
    if not datasets:
        raise HTTPException(status_code=400, detail="No datasets available. Upload at least one dataset first.")

    inv_id = str(uuid.uuid4())[:8]
    dataset_paths = {d.filename: d.file_path for d in datasets}

    start = time.perf_counter()
    initial_state: dict[str, Any] = {
        "investigation_id": inv_id,
        "objective": req.objective,
        "constraints": req.constraints,
        "industry": req.industry,
        "dataset_paths": dataset_paths,
        "profiles": [],
        "relationships": [],
        "kpis": {},
        "anomalies": [],
        "segments": [],
        "root_causes": [],
        "strategies": [],
        "simulations": [],
        "critic_verdict": {},
        "final_report": {},
        "agent_trace": [],
        "loop_count": 0,
    }

    result = investigation_graph.invoke(initial_state)
    elapsed = round(time.perf_counter() - start, 2)

    record = InvestigationRecord(
        id=inv_id,
        objective=req.objective,
        constraints=req.constraints,
        industry=req.industry,
        status="completed",
        dataset_ids=[d.id for d in datasets],
        agent_trace=result.get("agent_trace", []),
        kpis=result.get("kpis", {}),
        anomalies=result.get("anomalies", []),
        root_causes=result.get("root_causes", []),
        strategies=result.get("strategies", []),
        simulations=result.get("simulations", []),
        critic_verdict=result.get("critic_verdict", {}),
        final_report=result.get("final_report", {}),
        evidence_coverage=result.get("critic_verdict", {}).get("evidence_coverage_pct", 0.0),
        execution_time_sec=elapsed,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "id": record.id,
        "status": record.status,
        "objective": record.objective,
        "execution_time_sec": record.execution_time_sec,
        "evidence_coverage": record.evidence_coverage,
        "agent_trace": record.agent_trace,
        "kpis": record.kpis,
        "anomalies": record.anomalies,
        "root_causes": record.root_causes,
        "simulations": record.simulations,
        "critic_verdict": record.critic_verdict,
        "final_report": record.final_report,
    }


@router.get("/investigations")
def list_investigations(db: Session = Depends(get_db)):
    records = db.query(InvestigationRecord).order_by(InvestigationRecord.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "objective": r.objective,
            "status": r.status,
            "evidence_coverage": r.evidence_coverage,
            "execution_time_sec": r.execution_time_sec,
            "kpis": r.kpis,
            "anomalies": r.anomalies,
            "root_causes": r.root_causes,
            "simulations": r.simulations,
            "critic_verdict": r.critic_verdict,
            "agent_trace": r.agent_trace,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in records
    ]


@router.post("/decisions/approve")
def approve_decision(req: DecisionApprovalRequest, db: Session = Depends(get_db)):
    dec_id = str(uuid.uuid4())[:8]
    record = DecisionHistoryRecord(
        id=dec_id,
        investigation_id=req.investigation_id,
        selected_strategy=req.selected_strategy,
        expected_outcome=req.expected_outcome,
        outcome_status="approved",
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"id": record.id, "status": record.outcome_status, "selected_strategy": record.selected_strategy}


@router.post("/decisions/{decision_id}/feedback")
def submit_feedback(decision_id: str, req: DecisionFeedbackRequest, db: Session = Depends(get_db)):
    record = db.query(DecisionHistoryRecord).filter(DecisionHistoryRecord.id == decision_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Decision not found")
    record.actual_outcome = req.actual_outcome
    record.impact_score = req.impact_score
    record.feedback_notes = req.feedback_notes
    record.outcome_status = "evaluated"
    db.commit()
    return {"id": record.id, "status": record.outcome_status, "impact_score": record.impact_score}


@router.get("/decisions")
def list_decisions(db: Session = Depends(get_db)):
    records = db.query(DecisionHistoryRecord).order_by(DecisionHistoryRecord.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "investigation_id": r.investigation_id,
            "selected_strategy": r.selected_strategy,
            "expected_outcome": r.expected_outcome,
            "actual_outcome": r.actual_outcome,
            "outcome_status": r.outcome_status,
            "impact_score": r.impact_score,
            "feedback_notes": r.feedback_notes,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in records
    ]
