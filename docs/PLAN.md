# Paperio ARM Compatibility Plan

## Problem Statement
PyMuPDF (fitz) fails to install on ARM (armv7l/32-bit) architecture because:
1. No official pre-built wheels for armv7l on PyPI
2. Source compilation takes 30+ minutes and often fails due to memory/compatibility issues

## Solution: Use piwheels Pre-built Wheels

**piwheels** (https://www.piwheels.org) maintains pre-built ARM wheels for Raspberry Pi ecosystem.

### Available PyMuPDF Versions on piwheels for armv7l
| Version | Python Versions | Status |
|---------|----------------|--------|
| **1.22.5** | cp39, cp311, cp313 | ✅ Recommended |
| 1.22.3 | cp37, cp39, cp311, cp313 | ✅ Available |
| 1.21.1 | cp37, cp39, cp311, cp313 | ✅ Available |

**Note**: PyMuPDF 1.23+ builds fail on piwheels due to architectural changes.

## Implementation Steps

### Step 1: Update requirements.txt
- Pin `pymupdf==1.22.5` (newest version with armv7l wheels)
- Remove platform markers (piwheels provides the wheel)

### Step 2: Update backend/Dockerfile
- Add `--extra-index-url https://www.piwheels.org/simple` to pip install
- Remove unnecessary build dependencies (`libmupdf-dev`, `mupdf-tools`, `swig`) since we use pre-built wheel

### Step 3: Rebuild and Test
- Prune Docker to free space
- Rebuild backend container
- Test file upload and URL submission

## API Compatibility Check
PyMuPDF 1.22.5 supports all APIs used in `backend/services/pdf_parser.py`:
- ✅ `fitz.open()` - Open PDF documents
- ✅ `doc.metadata` - Extract document metadata
- ✅ `page.get_text("dict")` - Structured text extraction
- ✅ `page.get_images()` - List embedded images
- ✅ `page.get_image_bbox()` - Get image dimensions
- ✅ `doc.extract_image()` - Extract image bytes

## Fallback Options

If piwheels fails (glibc mismatch), alternatives:
1. **Debian trixie base image** - Has `python3-pymupdf` 1.25.4 for armhf
2. **Pure-Python alternatives** - `pdfplumber` + `pypdf` (requires code refactoring)

## References
- piwheels PyMuPDF: https://www.piwheels.org/project/PyMuPDF/
- PyMuPDF changelog: https://pymupdf.readthedocs.io/en/latest/changes.html
