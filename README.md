# conversational-agent

Backend MVP de un agente de voz conversacional. Recibe audio en streaming desde un cliente local, lo transcribe con Deepgram (modelo Flux), clasifica la intención del usuario con un LLM y genera una respuesta en texto cuando la intención lo requiere.

---

## Requisitos

- Docker ≥ 24 y Docker Compose v2
- O Python 3.12+ si prefieres ejecutar localmente
- Claves de API de Deepgram y de un proveedor compatible con OpenAI (p. ej. OpenAI, Azure, Ollama…)

---

## Configuración

Copia el fichero de ejemplo y rellena tus claves:

```bash
cp .env.example .env
```

Variables obligatorias en `.env`:

| Variable | Descripción |
|---|---|
| `DEEPGRAM_API_KEY` | Clave de Deepgram |
| `OPENAI_API_KEY` | Clave del proveedor LLM |
| `OPENAI_MODEL` | Nombre del modelo, p. ej. `gpt-4o-mini` |
| `OPENAI_BASE_URL` | URL base del proveedor (por defecto `https://api.openai.com/v1`) |

Variables opcionales (con valores por defecto):

| Variable | Por defecto | Descripción |
|---|---|---|
| `DEEPGRAM_MODEL` | `flux-general-multi` | Modelo Deepgram (EN+ES) |
| `DEEPGRAM_LANGUAGE` | `multi` | Detección automática de idioma |
| `HOST` | `0.0.0.0` | Dirección de escucha |
| `PORT` | `8000` | Puerto de escucha |
| `PROMPTS_DIR` | `prompts` | Directorio de prompts |
| `RELOAD` | `false` | Hot-reload de uvicorn (solo desarrollo) |

---

## Ejecución

### Producción (Docker)

```bash
docker compose -f docker-compose.yml up -d --build
```

El flag `-f` evita que Docker Compose cargue `docker-compose.override.yml`, garantizando que el contenedor arranca sin volúmenes ni reload.

### Desarrollo con hot-reload (Docker)

El fichero `docker-compose.override.yml` monta el código fuente y activa el reload automático de uvicorn. Basta con:

```bash
docker compose up --build
```

Docker Compose carga el override automáticamente. Cualquier cambio en `app/` o en los prompts se refleja sin redesplegar.

### Desarrollo local (sin Docker)

```bash
pip install -r requirements.txt
RELOAD=true python main.py
```

---

## Endpoints

### HTTP

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/health` | Health check — devuelve `{"status": "ok"}` |
| `GET` | `/` | Interfaz web (frontend) |
| `GET` | `/docs` | Swagger UI (solo endpoints HTTP) |

### WebSocket

```
ws://localhost:8000/ws/{session_id}
```

`session_id` es cualquier string que identifique la sesión (p. ej. un UUID).

El cliente **envía** bytes de audio crudo (PCM linear16, 16 kHz, mono) y **recibe** mensajes JSON:

| Campo `type` | Descripción |
|---|---|
| `transcript` | Transcripción del usuario. `is_final: true` indica enunciado completo. |
| `response` | Respuesta de texto del agente. |

Ejemplo de mensaje recibido:

```json
{"type": "transcript", "text": "¿Cuál es la capital de Francia?", "is_final": true}
{"type": "response",   "text": "La capital de Francia es París."}
```

#### Ejemplo mínimo con Python

```python
import asyncio
import wave
import websockets

async def main():
    uri = "ws://localhost:8000/ws/sesion-001"
    async with websockets.connect(uri) as ws:
        with wave.open("audio.wav", "rb") as f:
            while chunk := f.readframes(4096):
                await ws.send(chunk)
        # Escuchar respuestas
        async for msg in ws:
            print("Agente:", msg)

asyncio.run(main())
```

#### Ejemplo con wscat (CLI)

```bash
# Instalar: npm install -g wscat
wscat -c ws://localhost:8000/ws/sesion-001
```

---

## Lógica del agente

El agente **solo responde** cuando detecta que el usuario hace una pregunta o presenta un problema. En el resto de casos (el usuario explica algo, responde, etc.) escucha sin intervenir.

- Responde en **español** si detecta español.
- Responde en **inglés** si detecta inglés.

---

## Frontend

El backend incluye una interfaz web mínima accesible en `http://localhost:8000/` una vez arrancado el servidor.

```
app/infrastructure/api/front/
├── index.html   # UI — layout, estilos CSS
└── client.js    # Lógica: captura de micro, WebSocket, renderizado de mensajes
```

**Flujo de uso:**
1. Abre `http://localhost:8000/` en el navegador.
2. Pulsa **Iniciar** — el navegador pide permiso de micrófono y abre la sesión WebSocket.
3. Habla con normalidad — la tira inferior muestra la transcripción en tiempo real.
4. Cuando el agente detecta una pregunta o problema, responde con un bocadillo morado.
5. Pulsa **Parar** para cerrar la sesión.

**Detalles técnicos del cliente:**
- Captura audio con `getUserMedia` y lo procesa con `ScriptProcessorNode`.
- Downsamplea al vuelo desde la frecuencia nativa del hardware a 16 kHz.
- Convierte a PCM linear16 (Int16) y envía los chunks por WebSocket.
- Interpreta mensajes JSON del servidor (`type: "transcript"` / `type: "response"`).
- No depende de ninguna librería externa — HTML, CSS y JS vanilla puros.

---

## Arquitectura

El proyecto sigue arquitectura hexagonal:

```
app/
├── domain/          # Entidades, value objects, enums — sin dependencias externas
├── application/     # Casos de uso, orquestador, puertos (interfaces), DTOs
└── infrastructure/  # Adaptadores (Deepgram, OpenAI), API, config, logging, prompts
prompts/             # Ficheros .txt con los prompts, cargados en runtime
tests/               # Pruebas unitarias por capa
```

Dirección de dependencias (la flecha indica "puede importar de"):

```
domain        ◄──  application  ◄──  infrastructure
        ↖────────────────────────────────────
```

- `domain` no importa de ninguna otra capa.
- `application` solo importa de `domain`.
- `infrastructure` puede importar de `application` y de `domain`, pero nunca al revés.

---

## Tests

```bash
pytest
```
