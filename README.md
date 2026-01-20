# SDP_13

Bill parsing and processing system with OCR capabilities.

## Setup

### 1. Install Dependencies

Required packages:
- `numpy` - Numerical operations
- `pymupdf` - PDF processing
- `python-dotenv` - Environment variable management
- `paddleocr` - OCR text extraction
- `pillow` - Image processing
- `pydantic` - Data validation
- `openai` - OpenAI API integration
- `pytest` - Testing framework
- `python-dateutil` - Date Manipulation
- `fastapi` - Frontend/Backend API integration


**NOTE:** 
- more might be missing (I forgot some lol)
- if you see some I forgot please add them above

### 2. Environment Variables

Create a `.env` file in the project root:

```bash
API_KEY=your_openai_api_key_here
```

## Testing

Run all tests:
```bash
python -m pytest tests/ -v
```

Run specific test file:
```bash
python -m pytest tests/backend/core/test_bill_parser.py -v
```

Run specific test:
```bash
python -m pytest tests/backend/core/test_bill_parser.py::test_find_account_number -v
```

**Options:**
- `-v` - Verbose output (shows each test name)
- `-s` - Show print statements
- `-x` - Stop on first failure
