from functools import wraps
import time
import pypdfium2
import uuid
import hashlib
from typing import BinaryIO
from fastapi import UploadFile

def generate_file_id() -> str:
    return str(uuid.uuid4())

def get_file_hash(file: BinaryIO) -> str:
    hash_sha256 = hashlib.sha256()
    file.seek(0)
    for chunk in iter(lambda: file.read(4096), b""):
        hash_sha256.update(chunk)
    file.seek(0)
    return hash_sha256.hexdigest()

def validate_pdf_file(file: UploadFile) -> bool:
    if not file.content_type == "application/pdf":
        return False
        
    file.file.seek(0)
    header = file.file.read(4)
    file.file.seek(0)
    
    return header == b'%PDF'

def save_upload_file(upload_file: UploadFile, destination: str) -> None:
    with open(destination, "wb") as buffer:
        buffer.write(upload_file.file.read())

def extract_text_from_pdf(pdf_path: str) -> str:
    try:
        pdf = pypdfium2.PdfDocument(pdf_path)
        
        text = ""
        for page in pdf:
            text += page.get_textpage().get_text_bounded()
        
        pdf.close()
        
        return text
    except Exception as e:
        raise Exception(f"Failed to extract text from PDF: {str(e)}")

def get_file_hash_from_path(file_path: str) -> str:
    hash_sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_sha256.update(chunk)
    return hash_sha256.hexdigest()

def retry_on_error(max_retries=3, delay=1):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    print(f"Attempt {attempt + 1}/{max_retries} failed: {str(e)}")
                    if attempt < max_retries - 1:
                        sleep_time = delay * (2 ** attempt)  # Exponential backoff
                        print(f"Retrying in {sleep_time} seconds...")
                        time.sleep(sleep_time)
                    else:
                        print(f"All {max_retries} attempts failed")
            
            raise last_exception
        return wrapper
    return decorator