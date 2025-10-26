from fastapi import HTTPException

class DocumentUploadError(HTTPException):
    def __init__(self, detail: str = "Failed to upload document"):
        super().__init__(status_code=500, detail=detail)

class InvalidFileTypeError(HTTPException):
    def __init__(self, detail: str = "Invalid file type. Only PDF files are allowed"):
        super().__init__(status_code=400, detail=detail)

class DocumentNotFoundError(HTTPException):
    def __init__(self, detail: str = "Document not found"):
        super().__init__(status_code=404, detail=detail)

class EvaluationNotFoundError(HTTPException):
    def __init__(self, detail: str = "Evaluation not found"):
        super().__init__(status_code=404, detail=detail)