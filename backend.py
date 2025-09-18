from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from docling.document_converter import DocumentConverter
import tempfile
import os
from typing import Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Docling Document Extractor API",
    description="Upload documents and extract content using Docling",
    version="1.0.0"
)

# Initialize the DocumentConverter
converter = DocumentConverter()

# Supported file types
SUPPORTED_EXTENSIONS = {
    ".pdf", ".docx", ".doc", ".pptx", ".ppt", 
    ".html", ".htm", ".txt", ".md"
}

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Docling Document Extractor API",
        "supported_formats": list(SUPPORTED_EXTENSIONS),
        "endpoints": {
            "/upload": "POST - Upload a file for extraction",
            "/upload-url": "POST - Extract from URL",
            "/health": "GET - Health check"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "docling-extractor"}

@app.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    output_format: str = "markdown"
):
    """
    Upload a file and extract its content using Docling
    
    Args:
        file: The uploaded file
        output_format: Output format (markdown, json, text)
    
    Returns:
        Extracted content in the specified format
    """
    
    # Validate file extension
    file_extension = os.path.splitext(file.filename)[1].lower()
    if file_extension not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Supported: {list(SUPPORTED_EXTENSIONS)}"
        )
    
    # Validate output format
    if output_format not in ["markdown", "json", "text"]:
        raise HTTPException(
            status_code=400,
            detail="output_format must be one of: markdown, json, text"
        )
    
    try:
        # Create a temporary file to save the uploaded content
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as tmp_file:
            # Read and write file content
            content = await file.read()
            tmp_file.write(content)
            tmp_file_path = tmp_file.name
        
        logger.info(f"Processing file: {file.filename} ({len(content)} bytes)")
        
        # Convert the document using Docling
        result = converter.convert(tmp_file_path)
        
        # Generate response based on output format
        if output_format == "markdown":
            extracted_content = result.document.export_to_markdown()
            content_type = "text/markdown"
        elif output_format == "json":
            extracted_content = result.document.export_to_dict()
            content_type = "application/json"
        else:  # text
            extracted_content = result.document.export_to_text()
            content_type = "text/plain"
        
        # Clean up temporary file
        os.unlink(tmp_file_path)
        
        return {
            "filename": file.filename,
            "file_size": len(content),
            "output_format": output_format,
            "content": extracted_content,
            "metadata": {
                "pages": len(result.document.pages) if hasattr(result.document, 'pages') else None,
                "content_type": content_type
            }
        }
        
    except Exception as e:
        # Clean up temporary file if it exists
        if 'tmp_file_path' in locals():
            try:
                os.unlink(tmp_file_path)
            except:
                pass
        
        logger.error(f"Error processing file {file.filename}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing file: {str(e)}"
        )



if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)