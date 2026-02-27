from sqlalchemy.orm import Session
from models import AnalysisResult

def create_analysis(db: Session, query: str, filename: str):
    new_record = AnalysisResult(
        query=query,
        filename=filename,
        status="processing",
        result=None
    )
    db.add(new_record)
    db.commit()
    db.refresh(new_record)
    return new_record


def update_analysis(db: Session, record_id: int, status: str, result: str):
    record = db.query(AnalysisResult).filter(AnalysisResult.id == record_id).first()
    if record:
        record.status = status
        record.result = result
        db.commit()
        db.refresh(record)
    return record


def get_analysis(db: Session, record_id: int):
    return db.query(AnalysisResult).filter(AnalysisResult.id == record_id).first()
