#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p .tmp data bin
export TMPDIR="$PWD/.tmp" PIP_CACHE_DIR="$PWD/.tmp/cache" PYTHONDONTWRITEBYTECODE=1 FLASK_SKIP_DOTENV=1
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
py=.venv/bin/python
if [ -x .venv/reader/bin/python ] && .venv/reader/bin/python -c 'import flask,c2pa,rapidocr_onnxruntime,waitress' 2>/dev/null; then
 py=.venv/reader/bin/python
fi
if ! "$py" -c 'import flask,PIL,numpy,openpyxl,piexif,requests,rapidocr_onnxruntime,waitress' 2>/dev/null; then
 "$py" -m pip install -r requirements.txt
fi
if "$py" -c 'import sys;sys.exit(sys.version_info<(3,10))' && ! "$py" -c 'import c2pa' 2>/dev/null; then
 "$py" -m pip install c2pa-python==0.39.1 || echo 'C2PA 仅字节解析'
fi
if [ "$(uname -s)" = Darwin ] && [ "${OCR_BACKEND:-auto}" != rapidocr ] && { [ ! -x bin/vision_ocr ] || [ vision.swift -nt bin/vision_ocr ]; }; then
 /usr/bin/swiftc -module-cache-path .tmp/modules vision.swift -o bin/vision_ocr || echo 'Vision 不可用，改用 RapidOCR'
fi
exec "$py" app.py
