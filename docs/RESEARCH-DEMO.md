# NômAR research demo — EXP-09

Base: remiyoo/NomAR@67516f2484025a2f97265df27850092daac0882c. This fork branch does not replace main or Astra's PR. Default baseline remains V5 Server. Snapshot profiles: baseline, plaque (V6 Small), book (V6 Medium + frozen EXP-09 order). Book requires right-to-left; Live AR continues to call the baseline. No automatic type classifier, Gemini, or ground-truth-dependent recognition. Development CER 38.48% is post-hoc manual routing, not an independently evaluated app result. Original-size uploads retain file bytes. Other sizes and camera frames are encoded as JPEG.

Python 3.12, Node 22.13+ (or compatible 22 LTS), in clean checkout:

```sh
python -m pip install -r server/requirements-dev.txt
# Choose the correct official Paddle wheel for your runtime. CPU example:
python -m pip install paddlepaddle==3.2.0 -i https://www.paddlepaddle.org.cn/packages/stable/cpu/
python -m pip install paddleocr==3.7.0
NOMAR_OCR_BACKEND=paddle NOMAR_DEVICE=cpu python -m uvicorn server.app:app --host 127.0.0.1 --port 8000
# In another terminal:
cd web
npm ci
npm run dev -- --host 127.0.0.1 --port 4173
```

Open http://127.0.0.1:4173, enter http://127.0.0.1:8000, select a profile, upload image, recognize and export JSON. Initial load of each model may take time; model load failures are errors, never silently fall back to another model. For GPU install the appropriate GPU wheel instead and set NOMAR_DEVICE=gpu:0. Three models may coexist in memory; measure resources before production use.

Browser test from repo root: install playwright, run python -m playwright install chromium, then python scripts/research_demo_e2e.py --real (remove --real for a MOCK-only API). Outputs include screenshots and JSON. Test data must be present for the book case. The fake backend is clearly marked and must not be used as OCR evidence. Independent 70-page evaluation is still required.
