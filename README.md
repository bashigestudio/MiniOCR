# MiniOCR

**A featherweight local OCR desktop tool powered by RapidOCR (PP-OCRv6 + ONNX Runtime).**

MiniOCR extracts text from images and scanned PDFs entirely on your machine — no internet, no cloud, no heavy frameworks. It wraps [RapidOCR](https://github.com/RapidAI/RapidOCR) (PP-OCRv6 models converted to ONNX) in a clean tkinter GUI for fast, private, offline text recognition.

---

## Why MiniOCR + RapidOCR?

Most OCR tools require installing a full deep learning framework (PaddlePaddle, PyTorch, TensorFlow) just to run inference. That's hundreds of megabytes of dependencies for a single task.

RapidOCR eliminates this: the PP-OCRv6 models are pre-converted to ONNX format and shipped directly in the package. The only runtime needed is **ONNX Runtime** — a lightweight, cross-platform inference engine.

| Aspect | Traditional OCR (PaddleOCR) | MiniOCR (RapidOCR) |
|--------|---------------------------|-------------------|
| Framework install | PaddlePaddle 200+ MB | None needed |
| Model download | ~178 MB at first run | Bundled in package |
| Python support | Up to 3.13 only | 3.8 – 3.14 |
| Inference speed | Moderate | **2–5× faster** |
| Total install size | ~800 MB | **~100 MB** |

---

## Highlights

- **Blazing fast** — ONNX Runtime inference has no framework overhead; typically 2–5 seconds per A4 page on CPU
- **Tiny footprint** — PP-OCRv6 small models (det + rec + cls) ship inside the pip package; total install ~100 MB
- **Zero framework dependency** — no PaddlePaddle, no PyTorch, no CUDA toolkit required
- **Python 3.14 ready** — ONNX Runtime supports Python 3.12, 3.13, and 3.14
- **Fully offline** — all ONNX models are pre-bundled; zero downloads at runtime
- **PDF support** — PDF pages are rendered via PyMuPDF then fed to OCR
- **Batch queue** — add multiple files; they process sequentially with live progress
- **One-click GUI** — full tkinter interface: file picker, progress bar, real-time results
- **Portable** — single directory, no installer, no registry changes

---

## How It Works

```
Image file (PNG, JPG, BMP, ...)
    or
PDF file ──→ [PyMuPDF] ──→ page images as numpy arrays
                    │
                    ▼
         ┌─────────────────────┐
         │   RapidOCR Engine   │
         │  (ONNX Runtime)     │
         │                     │
         │  det_small.onnx     │
         │  cls_mobile.onnx    │
         │  rec_small.onnx     │
         └─────────┬───────────┘
                    │
                    ▼
         Formatted text (per file)
                    │
                    ▼
         GUI display / .txt export / clipboard
```

The pipeline runs entirely inside RapidOCR's ONNX Runtime session. All three ONNX models are bundled at `venv/Lib/site-packages/rapidocr/models/`.

---

## Requirements

| Component | Supported |
|-----------|-----------|
| Python    | 3.8 – 3.14 |
| OS        | Windows 10/11 (64-bit), Linux, macOS |
| CPU       | Any x86_64 (no special instructions required) |
| GPU (opt) | NVIDIA CUDA (install `onnxruntime-gpu`) or DirectML on Windows |

No PaddlePaddle, no CUDA toolkit, no cuDNN needed for CPU inference.

---

## Installation

### 1. Open the project folder

```powershell
cd MiniOCR
```

### 2. (Recommended) Create a virtual environment

```powershell
python -m venv venv
venv\Scripts\activate
```

### 3. Install dependencies (everything in one command)

```powershell
pip install -r requirements.txt
```

This installs: `rapidocr` (with bundled ONNX models), `onnxruntime`, `PyMuPDF`, `Pillow`.

### 4. Verify installation

```powershell
venv\Scripts\python -c "from rapidocr import RapidOCR; print('RapidOCR ready')"
```

---

## Usage

### Launch the GUI

**Double-click** `启动OCR工具.bat`, or run:

```powershell
venv\Scripts\python main.py
```

### Workflow

1. **Add files** — click `Add Images`, `Add PDF`, or `Add Files` to select input documents
2. **Choose language** — select from the dropdown (`ch` for Chinese/English, or `en`, `ja`, `ko`, etc.)
3. **(Optional)** Check `Use GPU` if you have installed `onnxruntime-gpu` and have an NVIDIA GPU
4. Click **Start OCR** — progress is shown in the status bar and indeterminate progress bar
5. **Review results** — recognized text streams into the result panel in real time (file by file)
6. **Save or copy** — use `Save Results` to write a `.txt` file, or `Copy All` to copy to clipboard

### Cancel

Click **Cancel** at any time. The current file finishes; remaining files are skipped.

---

## File Support

| Type | Extensions |
|------|-----------|
| Images | `.png` `.jpg` `.jpeg` `.bmp` `.tiff` `.tif` `.webp` |
| PDF | `.pdf` (image-based / scanned documents) |

---

## Project Layout

```
MiniOCR/
├── main.py              # tkinter GUI
├── ocr_engine.py        # RapidOCR wrapper class
├── pdf_handler.py       # PyMuPDF page rendering
├── config.py            # JSON config (~/.miniocr/config.json)
├── requirements.txt     # pip dependencies
├── download_models.py   # verification script (no download needed)
├── 启动OCR工具.bat       # Windows launcher
└── README.md
```

---

## Configuration

Persisted to `~/.miniocr/config.json`:

| Key | Default | Description |
|-----|---------|-------------|
| `language` | `ch` | Recognition language code |
| `use_gpu` | `false` | Enable GPU inference |
| `dpi` | `300` | PDF rendering resolution |
| `window_geometry` | `960x720` | Last window position / size |

---

## Performance Notes

- **First launch**: models are already inside the `rapidocr` package — no download wait.
- **CPU**: A typical A4 document (500–1000 Chinese characters) takes **2–5 seconds** on a modern x86 CPU.
- **GPU**: Install `onnxruntime-gpu` (`pip install onnxruntime-gpu`) and check `Use GPU`. Expect 3–5× speedup on CUDA-capable NVIDIA GPUs.
- **PDF pages**: each page is rendered at 300 DPI then passed to the OCR engine; multi-page PDFs are processed sequentially.

---

## Troubleshooting

| Problem | Root Cause | Fix |
|---------|-----------|-----|
| `ModuleNotFoundError: No module named 'rapidocr'` | missing dependency | `pip install -r requirements.txt` |
| `ModuleNotFoundError: No module named 'onnxruntime'` | missing ONNX Runtime | `pip install onnxruntime` |
| `ModuleNotFoundError: No module named 'fitz'` | missing PyMuPDF | `pip install PyMuPDF` |
| GPU option grayed out / not accelerating | `onnxruntime-gpu` not installed | `pip install onnxruntime-gpu` |
| OCR returns empty for a valid image | text height < 30 px or score < 0.5 threshold | Use higher-resolution image |
| Chinese text shows as garbage | language set incorrectly | Select `ch` in the dropdown |
| PDF fails silently | file is scanned at low resolution or PyMuPDF missing | Increase DPI in config; install PyMuPDF |
| Models not found after reinstall | cached stale models | `pip install --upgrade rapidocr` |

---

## License

MIT License. The OCR models originate from [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) (Apache 2.0) and are redistributed by [RapidOCR](https://github.com/RapidAI/RapidOCR) (Apache 2.0).

---

## Acknowledgements

- [RapidOCR](https://github.com/RapidAI/RapidOCR) — PP-OCRv6 ONNX models, inference orchestration
- [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) — baseline PP-OCR model training
- [ONNX Runtime](https://github.com/microsoft/onnxruntime) — cross-platform inference engine
- [PyMuPDF](https://pymupdf.readthedocs.io/) — PDF page rendering
- [Pillow](https://python-pillow.org/) — image processing utilities
