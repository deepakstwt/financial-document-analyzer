from celery_app import celery
from services import run_crew
from database import SessionLocal
from crud import create_analysis, update_analysis

@celery.task(name="tasks.analyze_document_task")
def analyze_document_task(query: str, file_path: str):
    db = SessionLocal()
    
    try:
        # 1️⃣ Create DB entry (processing)
        record = create_analysis(db, query=query, filename=file_path)
        
        # 2️⃣ Run Crew AI logic
        result = run_crew(query, file_path)

        # 3️⃣ Update DB (completed)
        update_analysis(
            db,
            record_id=record.id,
            status="completed",
            result=str(result)
        )

        return {
            "status": "completed",
            "record_id": record.id,
            "result": str(result)
        }

    except Exception as e:
        # Update DB (failed)
        if 'record' in locals():
            update_analysis(
                db,
                record_id=record.id,
                status="failed",
                result=str(e)
            )

        return {
            "status": "failed",
            "error": str(e)
        }

    finally:
        db.close()
