from fastapi import FastAPI, File, UploadFile, Form, HTTPException
import os
import uuid
import asyncio
from pydantic import BaseModel
from database import SessionLocal
from crud import get_analysis

from services import run_crew


app = FastAPI(title="Financial Document Analyzer")



@app.get("/")
async def root():
    """Health check endpoint"""
    return {"message": "Financial Document Analyzer API is running"}

class AnalysisResponse(BaseModel):
    status: str
    task_id: str
    file_processed: str

@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_document_endpoint(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights")
):
    """Analyze financial document and provide comprehensive investment recommendations"""
    from tasks import analyze_document_task
    
    file_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{file_id}.pdf"
    
    try:
        # Ensure data directory exists
        os.makedirs("data", exist_ok=True)
        
        # Save uploaded file
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Validate query
        if query=="" or query is None:
            query = "Analyze this financial document for investment insights"
            
        # Process the financial document with all analysts
        task = analyze_document_task.delay(query.strip(), file_path)
        
        return {
            "status": "processing",
            "task_id": task.id,
            "file_processed": file.filename
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing financial document: {str(e)}")
    
    finally:
        # Note: Do not delete file here, celery needs it!
        pass

@app.get("/status/{record_id}")
def get_status(record_id: int):
    db = SessionLocal()
    try:
        record = get_analysis(db, record_id)

        if not record:
            raise HTTPException(status_code=404, detail="Record not found")

        return {
            "id": record.id,
            "query": record.query,
            "status": record.status,
            "result": record.result,
            "created_at": record.created_at
        }
    finally:
        db.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)