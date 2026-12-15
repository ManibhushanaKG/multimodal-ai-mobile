const $ = (id) => document.getElementById(id);
const video = $("camera"), status = $("status");
const buttons = { start: $("start-camera"), capture: $("capture"), live: $("live-mode"), listen: $("listen") };
const LIVE_INTERVAL_MS = 10_000, WAKE_PHRASE = "start";
const REVERSE_GEOCODE_URL = "https://nominatim.openstreetmap.org/reverse";
let stream, liveTimer = null, liveMode = false, analysing = false;
let recognition = null, recognitionRunning = false, shouldListen = false, listeningFor = "wake", restartTimer = null;
let speaking = false, commandBusy = false, lastSpoken = "", lastSpokenAt = 0, lastLocation = null, locationRequest = null, readyAnnouncementPending = false;

function setStatus(message, options = {}) {
  status.textContent = message;
  if (options.speak) speak(message);
}
function cameraReady() { return stream && video.videoWidth > 0; }
function toggleCameraState(on) {
  document.querySelector(".camera-panel").classList.toggle("camera-on", on);
  $("camera-label").textContent = on ? "Camera ready" : "Camera off";
  buttons.capture.disabled = !on; buttons.live.disabled = !on;
}
async function startCamera(options = {}) {
  const announce = options.announce !== false;
  const announceErrors = options.announceErrors !== false;
  if (cameraReady()) return true;
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    setStatus("This browser cannot access a camera.", { speak: announceErrors }); return false;
  }
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false
    });
    video.srcObject = stream; await video.play(); toggleCameraState(true);
    setStatus("Camera ready. Say Start to activate me.", { speak: announce }); return true;
  } catch (_) {
    setStatus("Camera permission was denied or the camera is unavailable.", { speak: announceErrors });  return false;
  }
}
function frameBlob() {
  return new Promise((resolve, reject) => {
    if (!cameraReady()) return reject(new Error("The camera is not ready yet."));
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth; canvas.height = video.videoHeight;
    canvas.getContext("2d").drawImage(video, 0, 0);
    canvas.toBlob((blob) => blob ? resolve(blob) : reject(new Error("Could not capture the frame.")), "image/jpeg", 0.88);
  });
}
function resumeListeningAfterSpeech() {
  if (!shouldListen || speaking) return;
  clearTimeout(restartTimer); restartTimer = setTimeout(startRecognition, 350);
}
function speak(text) {
  if (!text || !window.speechSynthesis) return;
  const now = Date.now();
  if (text === lastSpoken && now - lastSpokenAt < 1500) return;
  lastSpoken = text; lastSpokenAt = now; speaking = true;
  if (recognitionRunning) recognition.abort();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "en-IN"; utterance.rate = Number($("speech-rate").value);
  const voice = speechSynthesis.getVoices().find((item) => item.lang === "en-IN");
  if (voice) utterance.voice = voice;
  utterance.onend = utterance.onerror = () => { speaking = false; resumeListeningAfterSpeech(); };
  speechSynthesis.cancel(); speechSynthesis.speak(utterance);
}
function showResult(data) {
  $("results").hidden = false;
  const spokenResponse = data.response || "No notable scene details were found.";
  $("response").textContent = spokenResponse;
  $("scene").textContent = data.scene || data.caption || "No scene label found.";
  $("ocr").textContent = data.ocr || "No readable text detected.";
  $("caption").textContent = data.caption || "No caption returned.";
  const list = $("objects"); list.replaceChildren();
  (data.priority_objects || []).forEach((item) => {
    const row = document.createElement("li");
    row.textContent = item.label + ": " + item.distance + ", " + item.position + " (" + Math.round(item.confidence * 100) + "% confidence)";
    list.append(row);
  });
  if (!list.children.length) list.textContent = "No objects detected.";
  setStatus("Analysis complete."); speak(spokenResponse);
}
async function analyze(options = {}) {
  const fromLive = options.fromLive === true;
  if (analysing) return false;
  if (!cameraReady() && !await startCamera()) return false;
  analysing = true; buttons.capture.disabled = true;
  setStatus("Analyzing objects, scene, and text.", { speak: !fromLive });
  try {
    const form = new FormData(); form.append("image", await frameBlob(), "capture.jpg");
    const response = await fetch("/analyze", { method: "POST", body: form });
    if (!response.ok) throw new Error("The analysis service returned an error.");
    showResult(await response.json()); return true;
  } catch (error) {
    setStatus(error.message || "Analysis could not complete.", { speak: true }); return false;
  } finally {
    analysing = false; buttons.capture.disabled = !cameraReady();
  }
}
function scheduleNextLiveAnalysis() {
  if (!liveMode) return;
  liveTimer = setTimeout(async () => {
    liveTimer = null; if (!liveMode) return;
    await analyze({ fromLive: true }); scheduleNextLiveAnalysis();
  }, LIVE_INTERVAL_MS);
}
async function startLiveMode() {
  if (liveMode) return;
  if (!cameraReady() && !await startCamera()) return;
  liveMode = true; buttons.live.setAttribute("aria-pressed", "true"); buttons.live.textContent = "Stop live mode";
  setStatus("Live mode started. I will analyze now, then every 10 seconds.", { speak: true });
  await analyze({ fromLive: true }); scheduleNextLiveAnalysis();
}
function stopLiveMode(options = {}) {
  if (!liveMode) return;
  liveMode = false; clearTimeout(liveTimer); liveTimer = null;
  buttons.live.setAttribute("aria-pressed", "false"); buttons.live.textContent = "Start live mode";
  setStatus("Live mode stopped.", { speak: options.announce !== false });
}
function toggleLiveMode() { return liveMode ? stopLiveMode() : startLiveMode(); }

function formatLocation(address) {
  const road = address.road || address.pedestrian || address.footway || address.path;
  const area = address.neighbourhood || address.suburb || address.city_district || address.quarter || address.hamlet;
  const city = address.city || address.town || address.village || address.municipality || address.county;
  const parts = [...new Set([area, city, address.state].filter(Boolean))];
  if (road) return "You are on " + [road, ...parts].join(", ") + ".";
  if (parts.length) return "You are near " + parts.join(", ") + ".";
  return "Your location is available, but a readable address could not be determined.";
}
async function reverseGeocode(latitude, longitude) {
  const url = new URL(REVERSE_GEOCODE_URL);
  url.search = new URLSearchParams({ format: "jsonv2", lat: latitude, lon: longitude, zoom: "18", addressdetails: "1", "accept-language": "en" });
  const response = await fetch(url, { headers: { Accept: "application/json" } });
  if (!response.ok) throw new Error("The location service is temporarily unavailable.");
  return formatLocation((await response.json()).address || {});
}
function setLocationStatus(text, announce) { $("location-text").textContent = text; if (announce) speak(text); }
function requestLocation(options = {}) {
  const announce = options.announce !== false;
  if (locationRequest) return locationRequest;
  if (!navigator.geolocation) {
    setLocationStatus("GPS is not supported by this browser.", true); return Promise.resolve();
  }
  setLocationStatus("Requesting your location.", announce);
  locationRequest = new Promise((resolve) => navigator.geolocation.getCurrentPosition(resolve, resolve, {
    enableHighAccuracy: true, timeout: 10000, maximumAge: 60000
  })).then(async (position) => {
    if (!position.coords) throw new Error("Location permission was denied or the location is unavailable.");
    const latitude = position.coords.latitude, longitude = position.coords.longitude;
    // GPS never accompanies /analyze; nearby repeat requests reuse the previous readable address.
    if (lastLocation && Math.abs(lastLocation.latitude - latitude) < 0.0001 && Math.abs(lastLocation.longitude - longitude) < 0.0001) return lastLocation.text;
    const text = await reverseGeocode(latitude, longitude);
    lastLocation = { latitude, longitude, text }; return text;
  }).then((text) => { setLocationStatus(text, announce); return text; })
    .catch((error) => setLocationStatus(error.message || "A readable location could not be retrieved.", true))
    .finally(() => { locationRequest = null; });
  return locationRequest;
}

function createRecognition() {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) return null;
  const instance = new Recognition();
  instance.lang = "en-IN"; instance.continuous = false; instance.interimResults = false; instance.maxAlternatives = 1;
  instance.onstart = () => {
    recognitionRunning = true;
    if (readyAnnouncementPending) {
      readyAnnouncementPending = false;
      setStatus("VisionAssist is ready. Say Start to activate me.", { speak: true });
    } else if (listeningFor === "wake") setStatus("Listening for Hey VisionAssist.");
  };
  instance.onresult = (event) => handleTranscript(event.results[event.results.length - 1][0].transcript);
  instance.onerror = (event) => {
    recognitionRunning = false;
    if (event.error === "aborted" || speaking) return;
    const messages = {
      "not-allowed": "Microphone permission was denied. Use the Start listening button after allowing microphone access.",
      "service-not-allowed": "Speech recognition is not available in this browser.",
      "no-speech": "I did not hear a command. Listening again."
    };
    setStatus(messages[event.error] || "Could not hear a command. Listening again.", { speak: event.error !== "no-speech" });
  };
  instance.onend = () => {
    recognitionRunning = false;
    if (shouldListen && !speaking) {
      clearTimeout(restartTimer); restartTimer = setTimeout(startRecognition, 250);
    }
  };
  return instance;
}
function startRecognition() {
  if (!shouldListen || speaking || commandBusy || recognitionRunning) return;
  recognition = recognition || createRecognition();
  if (!recognition) {
    shouldListen = false; setStatus("Speech recognition is not supported by this browser.", { speak: true }); return;
  }
  try { recognition.start(); } catch (_) { /* Browser may still be completing its previous session. */ }
}
function enableVoiceAssistant(options = {}) {
  shouldListen = true; listeningFor = "wake";
  readyAnnouncementPending = options.announce === true;
  startRecognition();
}
async function handleTranscript(transcript) {
  const heard = transcript.toLowerCase().trim();
  if (listeningFor === "wake") {
    const wakeIndex = heard.indexOf(WAKE_PHRASE);
    if (wakeIndex < 0) return;
    const command = heard.slice(wakeIndex + WAKE_PHRASE.length).trim();
    if (!command) {
      listeningFor = "command"; setStatus("VisionAssist activated. Please say a command.", { speak: true }); return;
    }
    await executeCommand(command); return;
  }
  listeningFor = "wake"; await executeCommand(heard);
}
async function executeCommand(command) {
  if (commandBusy) return;
  commandBusy = true;
  try {
    const normalized = command.toLowerCase(); listeningFor = "wake";
    if (normalized.includes("location") || normalized.includes("where am i") || normalized.includes("where are we")) await requestLocation();
    else if (normalized.includes("stop")) {
      stopLiveMode({ announce: false });
      setStatus("Assistant stopped. Say Hey VisionAssist whenever you are ready.", { speak: true });
    } else if (normalized.includes("live") || normalized.includes("start")) await startLiveMode();
    else if (normalized.includes("capture") || normalized.includes("describe") || normalized.includes("read")) await analyze();
    else setStatus("Say capture, describe scene, read text, start live mode, stop assistant, or ask for my location.", { speak: true });
  } finally {
    commandBusy = false;
    resumeListeningAfterSpeech();
  }
}

$("speech-rate").addEventListener("input", (event) => $("rate-value").textContent = Number(event.target.value).toFixed(1) + "×");
$("large-text").addEventListener("change", (event) => document.body.classList.toggle("large-text", event.target.checked));
$("high-contrast").addEventListener("change", (event) => document.body.classList.toggle("high-contrast", event.target.checked));
$("location").addEventListener("click", () => requestLocation());
buttons.start.addEventListener("click", () => startCamera());
buttons.capture.addEventListener("click", () => analyze());
buttons.live.addEventListener("click", () => toggleLiveMode());
buttons.listen.addEventListener("click", () => enableVoiceAssistant({ announce: true }));
window.addEventListener("DOMContentLoaded", () => {
  // Permission prompts happen at launch; buttons remain accessible fallbacks.
  startCamera({ announce: false }); enableVoiceAssistant({ announce: true }); requestLocation({ announce: false });
});
