from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.db.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class DatasetRecord(Base):
    __tablename__ = "datasets"

    id = Column(String, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    domain = Column(String, nullable=False)  # sales, inventory, customer, financial, other
    file_path = Column(String, nullable=False)
    row_count = Column(Integer, default=0)
    column_count = Column(Integer, default=0)
    profile_json = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utcnow)


class InvestigationRecord(Base):
    __tablename__ = "investigations"

    id = Column(String, primary_key=True, index=True)
    objective = Column(Text, nullable=False)
    constraints = Column(Text, default="")
    industry = Column(String, default="General")
    status = Column(String, default="pending")  # pending, running, completed, failed
    dataset_ids = Column(JSON, default=list)
    agent_trace = Column(JSON, default=list)
    kpis = Column(JSON, default=dict)
    anomalies = Column(JSON, default=list)
    root_causes = Column(JSON, default=list)
    strategies = Column(JSON, default=list)
    simulations = Column(JSON, default=list)
    critic_verdict = Column(JSON, default=dict)
    final_report = Column(JSON, default=dict)
    evidence_coverage = Column(Float, default=0.0)
    execution_time_sec = Column(Float, default=0.0)
    created_at = Column(DateTime, default=utcnow)

    decisions = relationship("DecisionHistoryRecord", back_populates="investigation")


class DecisionHistoryRecord(Base):
    __tablename__ = "decision_history"

    id = Column(String, primary_key=True, index=True)
    investigation_id = Column(String, ForeignKey("investigations.id"), nullable=False)
    selected_strategy = Column(String, nullable=False)
    expected_outcome = Column(Text, default="")
    actual_outcome = Column(Text, default="")
    outcome_status = Column(String, default="approved")  # approved, in_progress, evaluated
    impact_score = Column(Float, nullable=True)
    feedback_notes = Column(Text, default="")
    created_at = Column(DateTime, default=utcnow)
    evaluated_at = Column(DateTime, nullable=True)

    investigation = relationship("InvestigationRecord", back_populates="decisions")
