
import logging

from fastapi import APIRouter, UploadFile, File, HTTPException

from backend.services.document_service import process_pdf
from backend.services.csv_service import process_csv


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/upload",
    tags=["File Upload"]
)

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB


async def read_upload_file(file: UploadFile):
    """Read and validate uploaded file size."""

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required."
        )

    file_bytes = await file.read()

    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty."
        )

    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size cannot exceed 20 MB."
        )

    return file_bytes


@router.post("/pdf")
async def upload_pdf(file: UploadFile = File(...)):

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    file_bytes = await read_upload_file(file)

    try:
        result = process_pdf(
            file_bytes=file_bytes,
            filename=file.filename
        )

        return {
            "status": "success",
            "message": "PDF uploaded and processed successfully.",
            "data": result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        logger.exception("PDF upload failed")
        raise HTTPException(
            status_code=500,
            detail="Failed to process PDF."
        )


@router.post("/csv")
async def upload_csv(file: UploadFile = File(...)):

    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are allowed."
        )

    file_bytes = await read_upload_file(file)

    try:
        result = process_csv(
            file_bytes=file_bytes,
            filename=file.filename
        )

        return {
            "status": "success",
            "message": "CSV uploaded and stored successfully.",
            "data": result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        logger.exception("CSV upload failed")
        raise HTTPException(
            status_code=500,
            detail="Failed to process CSV."
        )
