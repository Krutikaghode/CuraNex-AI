from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ReportSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    filename: str
    content_type: str
    size_bytes: int
    status: str
    extraction_method: str
    page_count: int
    error: str | None
    created_at: datetime


class ReportDetail(ReportSummary):
    text: str


class ReportCount(BaseModel):
    count: int


class LabFinding(BaseModel):
    key: str
    label: str
    group: str
    value: float | None
    display_value: str
    unit: str
    reference: str
    status: str  # normal | borderline | abnormal
    note: str


class ReportAnalysis(BaseModel):
    report_id: int
    status: str  # normal | borderline | abnormal | unknown
    headline: str
    glycaemic_status: str | None
    summary: str
    positives: list[str]
    concerns: list[str]
    findings: list[LabFinding]
    lab_impression: str | None
    narrative: str | None = None
    narrative_model: str | None = None
    narrative_note: str | None = None
