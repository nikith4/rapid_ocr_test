"""
FastAPI Application - RapidOCR Service
Production-ready OCR service with authentication and monitoring
"""

import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, File, UploadFile, HTTPException, Security, Depends
from fastapi.security import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.status import HTTP_403_FORBIDDEN

from app.config import settings
from app.models import OCRResponse, OCRBaseRequest, HealthResponse, ErrorResponse
from app.ocr_service import OCRService

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global OCR service instance
ocr_service: Optional[OCRService] = None

# API Key authentication
api_key_header = APIKeyHeader(name="API-KEY", auto_error=False)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    global ocr_service
    
    # Startup
    logger.info("Starting RapidOCR service...")
    try:
        ocr_service = OCRService(use_gpu=settings.USE_GPU)
        logger.info("✓ OCR service initialized successfully")
    except Exception as e:
        logger.error(f"✗ Failed to initialize OCR service: {e}")
        raise
    
    # Optional: Initialize APM
    if settings.APM_ENABLED and settings.APM_SERVER_URL:
        try:
            from elasticapm.contrib.starlette import ElasticAPM, make_apm_client
            apm_config = {
                'SERVICE_NAME': settings.APM_SERVICE_NAME,
                'SERVER_URL': settings.APM_SERVER_URL,
                'SECRET_TOKEN': settings.APM_SECRET_TOKEN,
                'ENVIRONMENT': settings.APM_ENVIRONMENT,
            }
            apm_client = make_apm_client(apm_config)
            app.add_middleware(ElasticAPM, client=apm_client)
            logger.info("✓ Elastic APM initialized")
        except ImportError:
            logger.warning("Elastic APM enabled but package not installed")
        except Exception as e:
            logger.warning(f"Failed to initialize APM: {e}")
    
    # Optional: Initialize Sentry
    if settings.SENTRY_DSN:
        try:
            import sentry_sdk
            from sentry_sdk.integrations.starlette import StarletteIntegration
            from sentry_sdk.integrations.fastapi import FastApiIntegration
            
            sentry_sdk.init(
                dsn=settings.SENTRY_DSN,
                environment=settings.SENTRY_ENVIRONMENT,
                traces_sample_rate=settings.SENTRY_TRACES_SAMPLE_RATE,
                integrations=[
                    StarletteIntegration(),
                    FastApiIntegration(),
                ]
            )
            logger.info("✓ Sentry initialized")
        except ImportError:
            logger.warning("Sentry DSN provided but package not installed")
        except Exception as e:
            logger.warning(f"Failed to initialize Sentry: {e}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down RapidOCR service...")
    ocr_service = None


# Initialize FastAPI app
app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    description=settings.API_DESCRIPTION,
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Authentication dependency
async def verify_api_key(api_key: str = Security(api_key_header)):
    """Verify API key if authentication is enabled"""
    if not settings.ENABLE_AUTH:
        return True
    
    if api_key is None or api_key != settings.API_KEY:
        logger.warning(f"Invalid API key attempt: {api_key}")
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN,
            detail="Invalid or missing API key"
        )
    return True


# Routes
@app.get("/rapid", response_model=HealthResponse, tags=["Health"])
async def root():
    """Root endpoint - Health check"""
    return HealthResponse(
        status="healthy",
        service=settings.API_TITLE,
        version=settings.API_VERSION
    )


@app.get("/rapid/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        service=settings.API_TITLE,
        version=settings.API_VERSION
    )


@app.post(
    "/rapid/base",
    response_model=OCRResponse,
    tags=["OCR"],
    summary="OCR from Base64 image"
)
async def ocr_base64(
    request: OCRBaseRequest,
    authenticated: bool = Depends(verify_api_key)
):
    """
    Extract text from base64 encoded image
    
    - **image**: Base64 encoded image string (supports data URL format)
    
    Returns list of detected text boxes with coordinates and confidence scores
    """
    try:
        logger.info("Processing base64 OCR request")
        result = ocr_service.process_base64(request.image)
        return result
    
    except Exception as e:
        logger.error(f"Error in base64 OCR endpoint: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"OCR processing failed: {str(e)}"
        )


@app.post(
    "/rapid/form",
    response_model=OCRResponse,
    tags=["OCR"],
    summary="OCR from uploaded file"
)
async def ocr_file(
    file: UploadFile = File(..., description="Image file to process"),
    authenticated: bool = Depends(verify_api_key)
):
    """
    Extract text from uploaded image file
    
    - **file**: Image file (JPEG, PNG, etc.)
    
    Returns list of detected text boxes with coordinates and confidence scores
    """
    try:
        logger.info(f"Processing file OCR request: {file.filename}")
        
        # Read file contents
        file_bytes = await file.read()
        
        # Process with OCR
        result = ocr_service.process_file(file_bytes)
        return result
    
    except Exception as e:
        logger.error(f"Error in file OCR endpoint: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"OCR processing failed: {str(e)}"
        )


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            success=False,
            error=exc.detail,
            detail=str(exc)
        ).dict()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            success=False,
            error="Internal server error",
            detail=str(exc)
        ).dict()
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        workers=settings.WORKERS,
        log_level=settings.LOG_LEVEL.lower()
    )
