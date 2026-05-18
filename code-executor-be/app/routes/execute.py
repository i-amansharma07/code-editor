from fastapi import APIRouter
from app.schemas.execution import CodeExecutionRequest
from app.services.executor import execute_code

router = APIRouter()

@router.get("/")
def root() : 
    return  {
                "status": "success",
                "output": "Server is healthy :)"
            }

@router.post("/execute")
def execute(payload: CodeExecutionRequest):
    return execute_code(payload.language, payload.code)