"use strict";

/* ─── Constants ─────────────────────────────────────────────────────────────── */
const TARGET_SR  = 16000;   // Deepgram expects 16 kHz linear16 PCM
const CHUNK_SIZE = 4096;    // ScriptProcessor buffer size (samples at hardware rate)

/* ─── State ──────────────────────────────────────────────────────────────────── */
let ws          = null;
let audioCtx    = null;
let mediaStream = null;
let srcNode     = null;
let procNode    = null;
let sessionId   = null;
let recording   = false;

/* ─── DOM refs ───────────────────────────────────────────────────────────────── */
const btnStart   = document.getElementById("btnStart");
const btnClear   = document.getElementById("btnClear");
const chatLog    = document.getElementById("chatLog");
const emptyState = document.getElementById("emptyState");
const statusDot  = document.getElementById("statusDot");
const statusText = document.getElementById("statusText");
const sessionTag = document.getElementById("sessionTag");
const liveStrip  = document.getElementById("liveStrip");
const liveText   = document.getElementById("liveText");
const vuWrap     = document.getElementById("vuWrap");
const vuBar      = document.getElementById("vuBar");

/* ─── Status ─────────────────────────────────────────────────────────────────── */
function setStatus(cls, label) {
  statusDot.className = "status-dot " + (cls || "");
  statusText.textContent = label;
}

/* ─── Messages ───────────────────────────────────────────────────────────────── */
function addMsg(type, text) {
  // Remove the placeholder only the first time a real message is added
  if (emptyState.isConnected) emptyState.remove();

  const wrap = document.createElement("div");
  wrap.className = "msg " + type;

  if (type !== "system") {
    const label = document.createElement("div");
    label.className = "msg-label";
    label.textContent = type === "user" ? "Tú" : "Agente";
    wrap.appendChild(label);
  }

  const bubble = document.createElement("div");
  bubble.className = "msg-bubble";
  bubble.textContent = text;
  wrap.appendChild(bubble);

  chatLog.appendChild(wrap);
  chatLog.scrollTop = chatLog.scrollHeight;
}

/* ─── Live transcript strip ──────────────────────────────────────────────────── */
function showLive(text) {
  liveText.textContent = text || "Escuchando…";
  liveStrip.hidden = false;
}

function hideLive() {
  liveStrip.hidden = true;
  liveText.textContent = "Escuchando…";
}

/* ─── Audio pipeline ─────────────────────────────────────────────────────────── */

/**
 * Downsample a Float32 buffer from fromRate to TARGET_SR using a box filter.
 * A box filter averages each input window that maps to one output sample,
 * which is sufficient quality for speech recognition.
 */
function downsample(buf, fromRate) {
  if (fromRate === TARGET_SR) return buf;
  const ratio  = fromRate / TARGET_SR;
  const outLen = Math.floor(buf.length / ratio);
  const out    = new Float32Array(outLen);
  for (let i = 0; i < outLen; i++) {
    const start = Math.floor(i * ratio);
    const end   = Math.min(Math.floor((i + 1) * ratio), buf.length);
    let sum = 0;
    for (let j = start; j < end; j++) sum += buf[j];
    out[i] = sum / (end - start);
  }
  return out;
}

/** Convert Float32 PCM in [-1, 1] to signed Int16 PCM expected by Deepgram. */
function toInt16(buf) {
  const out = new Int16Array(buf.length);
  for (let i = 0; i < buf.length; i++) {
    const s = Math.max(-1, Math.min(1, buf[i]));
    out[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
  }
  return out;
}

async function startAudio() {
  mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });

  // Use the device's native sample rate; we downsample manually in the processor.
  audioCtx = new AudioContext();
  srcNode  = audioCtx.createMediaStreamSource(mediaStream);

  // ScriptProcessorNode is deprecated but universally supported.
  // For an MVP this is the safest cross-browser choice.
  procNode = audioCtx.createScriptProcessor(CHUNK_SIZE, 1, 1);

  procNode.onaudioprocess = (e) => {
    if (!ws || ws.readyState !== WebSocket.OPEN) return;
    const f32   = e.inputBuffer.getChannelData(0);

    // RMS level → VU meter
    let sum = 0;
    for (let i = 0; i < f32.length; i++) sum += f32[i] * f32[i];
    const rms   = Math.sqrt(sum / f32.length);
    const level = Math.min(100, rms * 600);   // scale: typical speech ≈ 0.02–0.15 RMS
    vuBar.style.width = level + "%";

    const down  = downsample(f32, audioCtx.sampleRate);
    const int16 = toInt16(down);
    ws.send(int16.buffer);
  };

  srcNode.connect(procNode);
  // procNode must be connected to the destination to fire onaudioprocess in all browsers
  procNode.connect(audioCtx.destination);
}

function stopAudio() {
  if (procNode) {
    procNode.disconnect();
    procNode.onaudioprocess = null;
    procNode = null;
  }
  if (srcNode)     { srcNode.disconnect(); srcNode = null; }
  if (mediaStream) { mediaStream.getTracks().forEach((t) => t.stop()); mediaStream = null; }
  if (audioCtx)    { audioCtx.close().catch(() => {}); audioCtx = null; }
}

/* ─── WebSocket ──────────────────────────────────────────────────────────────── */
function openWs() {
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  const url   = `${proto}//${window.location.host}/ws/${sessionId}`;
  ws = new WebSocket(url);

  ws.onopen = () => {
    setStatus("connected", "Conectado");
    addMsg("system", "Sesión iniciada — empieza a hablar.");
    showLive();
  };

  ws.onmessage = ({ data }) => {
    console.debug("[WS] raw message received:", data);
    let payload;
    try { payload = JSON.parse(data); } catch { return; }

    if (payload.type === "transcript") {
      if (payload.is_final) {
        hideLive();
        if (payload.text && payload.text.trim()) addMsg("user", payload.text.trim());
      } else {
        showLive(payload.text || "Escuchando…");
      }
    } else if (payload.type === "response") {
      hideLive();
      if (payload.text && payload.text.trim()) addMsg("agent", payload.text.trim());
    }
  };

  ws.onerror = () => {
    setStatus("", "Error");
    addMsg("system", "Error de conexión con el servidor.");
  };

  ws.onclose = () => {
    // Only react if the close was unexpected (user didn't press Stop)
    if (recording) {
      stopRecording();
      addMsg("system", "Conexión cerrada por el servidor.");
    }
  };
}

function closeWs() {
  if (ws) {
    ws.onclose = null;   // prevent duplicate UI updates when we close on purpose
    ws.close();
    ws = null;
  }
}

/* ─── Recording state ────────────────────────────────────────────────────────── */
function setRecording(on) {
  recording = on;
  if (on) {
    btnStart.innerHTML = "<span>⏹</span> Parar";
    btnStart.classList.add("danger");
    setStatus("recording", "Grabando");
    vuWrap.hidden = false;
  } else {
    btnStart.innerHTML = "<span>▶</span> Iniciar";
    btnStart.classList.remove("danger");
    hideLive();
    vuWrap.hidden = true;
    vuBar.style.width = "0%";
  }
}

function stopRecording() {
  closeWs();
  stopAudio();
  setRecording(false);
  setStatus("", "Desconectado");
  sessionTag.textContent = "";
}

/* ─── Button handlers ────────────────────────────────────────────────────────── */
btnStart.addEventListener("click", async () => {
  if (recording) {
    stopRecording();
    addMsg("system", "Sesión finalizada.");
    return;
  }

  sessionId = crypto.randomUUID();
  sessionTag.textContent = `ID: ${sessionId.slice(0, 8)}…`;
  setStatus("connecting", "Conectando…");
  btnStart.disabled = true;

  try {
    await startAudio();
    openWs();
    setRecording(true);
  } catch (err) {
    setStatus("", "Desconectado");
    addMsg("system", `No se pudo acceder al micrófono: ${err.message}`);
    stopAudio();
    sessionTag.textContent = "";
  } finally {
    btnStart.disabled = false;
  }
});

btnClear.addEventListener("click", () => {
  chatLog.innerHTML = "";
  // Only show the empty state placeholder when not actively recording
  if (!recording) chatLog.appendChild(emptyState);
});

/* ─── Init ───────────────────────────────────────────────────────────────────── */
setStatus("", "Desconectado");
