# VisionAssist AI v2

VisionAssist is a multimodal visual-assistance service for people with low vision. It retains the existing YOLO11s detection, Florence-2 captioning, EasyOCR, object-priority, scene-memory, and response-generation pipeline while exposing it to Streamlit, FastAPI, and Flutter-compatible clients.

YOLO11s is trained on the 80-category COCO label set, so its raw detections are treated as object-localization signals rather than unquestioned scene facts. The spoken response combines only reliable or safety-critical detections with Florence's scene description and EasyOCR text.

## Run locally

Create a Python 3.11 virtual environment, install dependencies, then run either interface:

```powershell
pip install -r requirements.txt
streamlit run streamlit_app.py
uvicorn app.main:app --reload
```

The first vision request downloads Florence-2 if it is not already cached. `yolo11s.pt` must remain in the repository root.

## API

`GET /health` returns service health.

`POST /analyze?confidence=0.65` accepts multipart field `image` (`JPEG`, `PNG`, or `WEBP`) and returns:

```json
{"scene":"kitchen","objects":[],"ocr":"","caption":"...","response":"...","priority_objects":[]}
```

`POST /voice-command` accepts `{ "transcript": "capture" }` and returns the normalized command and client action. Interactive documentation is available at `/docs` when FastAPI is running.

## Mobile web app

Run `uvicorn app.main:app --host 0.0.0.0 --port 8000` and open `http://localhost:8000` on the laptop, or `http://YOUR-LAPTOP-IP:8000` from a phone on the same Wi-Fi network. The mobile web client requests camera, microphone, and location access when it opens, then announces that VisionAssist is ready. Say `Hey VisionAssist`, then give a command. Live mode analyzes immediately and then waits exactly 10 seconds after each completed request before the next analysis, so requests never overlap. GPS stays out of image-analysis requests; the browser sends coordinates only to OpenStreetMap Nominatim reverse geocoding and speaks a road/area/city result when available.

## Voice controls

In a supported browser, no visual control is required after permissions are granted: say `Hey VisionAssist`, then say `capture`, `describe scene`, `read text`, `start live mode`, `stop live mode`, `where am I`, or `stop assistant`. A command can also follow the wake phrase in one utterance. Capture, describe, and read commands analyze the current camera frame; the assistant speaks statuses, results, and recoverable errors. Buttons remain available as accessible fallbacks. The microphone is paused while text-to-speech speaks so the assistant does not hear its own output.

Browser speech recognition, camera, and geolocation generally require HTTPS on a phone when the site is not localhost. SpeechRecognition is most reliable in Chromium-based browsers and may not be available in Firefox or iOS Safari. The public Nominatim service can rate-limit traffic; this client reuses nearby results and tells the user when a readable address cannot be retrieved. For production volume, configure a reverse-geocoding provider or a policy-compliant proxy.

Set `VISIONASSIST_CORS_ORIGINS` to a comma-separated allowlist in production. It defaults to `*` for development and Flutter integration.

## Architecture

```mermaid
flowchart LR
  Client[Streamlit / Flutter] --> API[FastAPI or shared AnalysisService]
  API --> YOLO[YOLO11s detection]
  API --> Florence[Florence-2 captioning]
  API --> OCR[EasyOCR]
  YOLO --> Priority[Priority ranking]
  Florence --> Response[Response generator]
  OCR --> Response
  Priority --> Response
  Live[Assistant live mode] --> Memory[Scene memory + state manager]
  Live --> Response
```

## Deployment notes

Streamlit Community Cloud can run `streamlit_app.py`. For GPU deployment, install the CUDA-compatible PyTorch build and the model modules automatically select CUDA and FP16 Florence inference. Keep secrets in Streamlit secrets or environment variables, never in source control.
