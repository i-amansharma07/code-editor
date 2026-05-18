from pydantic import BaseModel

class CodeExecutionRequest(BaseModel):
    language: str
    code: str

class CodeExecutionResponse(BaseModel):
    status: str
    output: str