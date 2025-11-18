"""
Pydantic models for request/response validation
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class OCRBox(BaseModel):
    """Single OCR detection box"""
    coordinates: List[List[int]] = Field(..., description="Box coordinates [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]")
    text: str = Field(..., description="Detected text")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Detection confidence score")


class OCRResponse(BaseModel):
    """OCR result response"""
    success: bool = Field(default=True, description="Whether OCR was successful")
    data: List[OCRBox] = Field(default_factory=list, description="List of detected text boxes")
    total_detections: int = Field(default=0, description="Total number of text detections")
    message: Optional[str] = Field(default=None, description="Optional message or error description")


class OCRBaseRequest(BaseModel):
    """Request model for base64 encoded image"""
    image: str = Field(..., description="Base64 encoded image string")


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = Field(default="healthy", description="Service status")
    service: str = Field(default="RapidOCR", description="Service name")
    version: str = Field(default="1.0.0", description="Service version")


class ErrorResponse(BaseModel):
    """Error response model"""
    success: bool = Field(default=False)
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(default=None, description="Detailed error information")
