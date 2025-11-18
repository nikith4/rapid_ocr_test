"""
OCR Service Module - Core RapidOCR functionality
"""

import base64
import io
import logging
from typing import List, Tuple, Optional
from PIL import Image
import numpy as np
from rapidocr_onnxruntime import RapidOCR

from app.models import OCRBox, OCRResponse

logger = logging.getLogger(__name__)


class OCRService:
    """RapidOCR service handler"""
    
    def __init__(self, use_gpu: bool = False):
        """
        Initialize RapidOCR engine
        
        Args:
            use_gpu: Whether to use GPU acceleration
        """
        try:
            self.engine = RapidOCR(use_gpu=use_gpu)
            logger.info(f"RapidOCR engine initialized (GPU: {use_gpu})")
        except Exception as e:
            logger.error(f"Failed to initialize RapidOCR: {e}")
            raise
    
    def decode_base64_image(self, base64_string: str) -> np.ndarray:
        """
        Decode base64 string to numpy array image
        
        Args:
            base64_string: Base64 encoded image
            
        Returns:
            numpy array image in RGB format
        """
        try:
            # Remove data URL prefix if present
            if "," in base64_string and base64_string.startswith("data:"):
                base64_string = base64_string.split(",", 1)[1]
            
            # Decode base64
            image_bytes = base64.b64decode(base64_string)
            image = Image.open(io.BytesIO(image_bytes))
            
            # Convert to RGB if necessary
            if image.mode != "RGB":
                image = image.convert("RGB")
            
            # Convert to numpy array
            return np.array(image)
        
        except Exception as e:
            logger.error(f"Error decoding base64 image: {e}")
            raise ValueError(f"Invalid base64 image: {str(e)}")
    
    def process_image_bytes(self, image_bytes: bytes) -> np.ndarray:
        """
        Convert image bytes to numpy array
        
        Args:
            image_bytes: Raw image bytes
            
        Returns:
            numpy array image in RGB format
        """
        try:
            image = Image.open(io.BytesIO(image_bytes))
            
            # Convert to RGB if necessary
            if image.mode != "RGB":
                image = image.convert("RGB")
            
            return np.array(image)
        
        except Exception as e:
            logger.error(f"Error processing image bytes: {e}")
            raise ValueError(f"Invalid image format: {str(e)}")
    
    def extract_text(self, image: np.ndarray) -> OCRResponse:
        """
        Extract text from image using RapidOCR
        
        Args:
            image: numpy array image (RGB format)
            
        Returns:
            OCRResponse with detected text boxes
        """
        try:
            # Run OCR
            result, elapse = self.engine(image)
            
            # elapse is a list of elapsed times, log the total
            total_time = sum(elapse) if isinstance(elapse, list) else elapse
            logger.info(f"OCR completed in {total_time:.3f}s")
            
            # Parse results
            if result is None or len(result) == 0:
                return OCRResponse(
                    success=True,
                    data=[],
                    total_detections=0,
                    message="No text detected in image"
                )
            
            # Format response
            ocr_boxes = []
            for detection in result:
                try:
                    coordinates = detection[0]  # [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
                    text = detection[1]  # Detected text
                    confidence = float(detection[2])  # Confidence score
                    
                    ocr_box = OCRBox(
                        coordinates=coordinates,
                        text=text,
                        confidence=confidence
                    )
                    ocr_boxes.append(ocr_box)
                
                except Exception as e:
                    logger.warning(f"Error parsing detection: {e}")
                    continue
            
            return OCRResponse(
                success=True,
                data=ocr_boxes,
                total_detections=len(ocr_boxes),
                message=f"Detected {len(ocr_boxes)} text region(s)"
            )
        
        except Exception as e:
            logger.error(f"OCR extraction error: {e}", exc_info=True)
            return OCRResponse(
                success=False,
                data=[],
                total_detections=0,
                message=f"OCR processing failed: {str(e)}"
            )
    
    def process_base64(self, base64_string: str) -> OCRResponse:
        """
        Process base64 encoded image
        
        Args:
            base64_string: Base64 encoded image
            
        Returns:
            OCRResponse with results
        """
        try:
            image = self.decode_base64_image(base64_string)
            return self.extract_text(image)
        except Exception as e:
            logger.error(f"Base64 processing error: {e}")
            return OCRResponse(
                success=False,
                data=[],
                total_detections=0,
                message=f"Failed to process base64 image: {str(e)}"
            )
    
    def process_file(self, file_bytes: bytes) -> OCRResponse:
        """
        Process uploaded file
        
        Args:
            file_bytes: Raw file bytes
            
        Returns:
            OCRResponse with results
        """
        try:
            image = self.process_image_bytes(file_bytes)
            return self.extract_text(image)
        except Exception as e:
            logger.error(f"File processing error: {e}")
            return OCRResponse(
                success=False,
                data=[],
                total_detections=0,
                message=f"Failed to process uploaded file: {str(e)}"
            )
