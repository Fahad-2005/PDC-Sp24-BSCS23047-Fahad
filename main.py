from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI()

# -------------------------------------------------------------------------
#  Custom Middleware Header
@app.middleware("http")
async def add_student_id_header(request: Request, call_next):
    response = await call_next(request)
    
    response.headers["X-Student-ID"] = "BSCS23047" 
    return response


# -------------------------------------------------------------------------
# DATABASE SIMULATION
# A simple shared document with an ID, content, and a version number.
# -------------------------------------------------------------------------
database = {
    1: {
        "id": 1, 
        "title": "StudySync Shared Notes", 
        "content": "Initial classroom notes.", 
        "version": 1  # Used to track changes
    }
}


# -------------------------------------------------------------------------
# ENDPOINT 1: Fetch the current document state
# -------------------------------------------------------------------------
@app.get("/documents/{doc_id}")
async def get_document(doc_id: int):
    if doc_id in database:
        return database[doc_id]
    return JSONResponse(status_code=404, content={"message": "Document not found"})


# -------------------------------------------------------------------------
# ENDPOINT 2: Naive Update (THE BUG)
# This blindly overwrites whatever is in the database.
# -------------------------------------------------------------------------
class NaiveUpdate(BaseModel):
    content: str

@app.put("/documents/{doc_id}/naive")
async def update_document_naive(doc_id: int, payload: NaiveUpdate):
    if doc_id not in database:
        return JSONResponse(status_code=404, content={"message": "Document not found"})
    
    # Overwrites content without checking if someone else edited it in the meantime
    database[doc_id]["content"] = payload.content
    return {"message": "Update successful (Naive)", "data": database[doc_id]}


# -------------------------------------------------------------------------
# ENDPOINT 3: Secure Update (THE FIX)
# This uses Optimistic Locking (Versioning) to prevent overwrites.
# -------------------------------------------------------------------------
class SecureUpdate(BaseModel):
    content: str
    version: int  # The client must send back the version number they read

@app.put("/documents/{doc_id}/secure")
async def update_document_secure(doc_id: int, payload: SecureUpdate):
    if doc_id not in database:
        return JSONResponse(status_code=404, content={"message": "Document not found"})
    
    current_doc = database[doc_id]
    
    # CONCURRENCY CHECK: If the client's version is outdated, block the save!
    if payload.version != current_doc["version"]:
        return JSONResponse(
            status_code=409, 
            content={
                "error": "Conflict", 
                "message": "Lost Update Detected! This document was modified by another user while you were editing."
            }
        )
    
    # Safe to save: Update content and increment version by 1
    current_doc["content"] = payload.content
    current_doc["version"] += 1 
    
    return {"message": "Update successful (Secure)", "data": current_doc}