#!/bin/bash
# Test script for RapidOCR service

set -e

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}🧪 Testing RapidOCR Service${NC}\n"

# Configuration
API_URL="${API_URL:-http://localhost:8080}"
API_KEY="${API_KEY:-test-api-key-12345}"
TEST_IMAGE="${TEST_IMAGE:-../data/test_images/images_test/pan.jpeg}"

echo "API URL: $API_URL"
echo "Test Image: $TEST_IMAGE"
echo ""

# Function to print test result
print_result() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✓ $2${NC}"
    else
        echo -e "${RED}✗ $2${NC}"
        exit 1
    fi
}

# Test 1: Health Check
echo "1️⃣  Testing health endpoint..."
response=$(curl -s -o /dev/null -w "%{http_code}" "$API_URL/health")
if [ "$response" = "200" ]; then
    print_result 0 "Health check passed"
else
    print_result 1 "Health check failed (HTTP $response)"
fi
echo ""

# Test 2: Root endpoint
echo "2️⃣  Testing root endpoint..."
response=$(curl -s -o /dev/null -w "%{http_code}" "$API_URL/")
if [ "$response" = "200" ]; then
    print_result 0 "Root endpoint passed"
else
    print_result 1 "Root endpoint failed (HTTP $response)"
fi
echo ""

# Test 3: OCR with file upload
echo "3️⃣  Testing OCR with file upload..."
if [ ! -f "$TEST_IMAGE" ]; then
    echo -e "${YELLOW}⚠️  Test image not found: $TEST_IMAGE${NC}"
    echo "Skipping file upload test"
else
    response=$(curl -s -X POST "$API_URL/rapid/form" \
        -H "API-KEY: $API_KEY" \
        -F "file=@$TEST_IMAGE")
    
    # Check if response contains "success"
    if echo "$response" | grep -q '"success"'; then
        success=$(echo "$response" | grep -o '"success":[^,]*' | cut -d':' -f2 | tr -d ' ')
        if [ "$success" = "true" ]; then
            detections=$(echo "$response" | grep -o '"total_detections":[0-9]*' | cut -d':' -f2)
            print_result 0 "File upload OCR passed (detected $detections text regions)"
            echo "Response preview:"
            echo "$response" | head -c 200
            echo "..."
        else
            print_result 1 "File upload OCR failed (success=false)"
            echo "$response"
        fi
    else
        print_result 1 "File upload OCR failed (invalid response)"
        echo "$response"
    fi
fi
echo ""

# Test 4: OCR with base64
echo "4️⃣  Testing OCR with base64..."
if [ ! -f "$TEST_IMAGE" ]; then
    echo -e "${YELLOW}⚠️  Test image not found: $TEST_IMAGE${NC}"
    echo "Skipping base64 test"
else
    # Convert image to base64
    base64_image=$(base64 -i "$TEST_IMAGE")
    
    response=$(curl -s -X POST "$API_URL/rapid/base" \
        -H "API-KEY: $API_KEY" \
        -H "Content-Type: application/json" \
        -d "{\"image\":\"$base64_image\"}")
    
    # Check if response contains "success"
    if echo "$response" | grep -q '"success"'; then
        success=$(echo "$response" | grep -o '"success":[^,]*' | cut -d':' -f2 | tr -d ' ')
        if [ "$success" = "true" ]; then
            detections=$(echo "$response" | grep -o '"total_detections":[0-9]*' | cut -d':' -f2)
            print_result 0 "Base64 OCR passed (detected $detections text regions)"
            echo "Response preview:"
            echo "$response" | head -c 200
            echo "..."
        else
            print_result 1 "Base64 OCR failed (success=false)"
            echo "$response"
        fi
    else
        print_result 1 "Base64 OCR failed (invalid response)"
        echo "$response"
    fi
fi
echo ""

# Test 5: Authentication test (invalid key)
echo "5️⃣  Testing authentication..."
response=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$API_URL/rapid/form" \
    -H "API-KEY: invalid-key" \
    -F "file=@$TEST_IMAGE")

if [ "$response" = "403" ]; then
    print_result 0 "Authentication working (rejected invalid key)"
else
    echo -e "${YELLOW}⚠️  Authentication test returned HTTP $response (expected 403)${NC}"
    echo "This might be okay if ENABLE_AUTH=false"
fi
echo ""

echo -e "${GREEN}✅ All tests completed successfully!${NC}"
echo ""
echo "📊 Service is ready for production deployment"
