# ArcChat

A self-hosted ChatGPT-style web app that runs Microsoft's Phi-3-mini entirely on your own hardware. Reword text, draft emails, ask questions. Nothing leaves your machine.

**Backend:** FastAPI + llama.cpp (via `llama-cpp-python`) with GGUF quantized models. GPU acceleration through Vulkan (AMD / Intel / Nvidia), CUDA, Metal, or ROCm depending on how you build the wheel.
**Frontend:** Nuxt 3 + Vue 3 + Tailwind CSS single page app with markdown rendering, syntax highlighting, and chat history in localStorage.

## Features

- Multi-turn chat with conversation memory and automatic context trimming
- Sidebar with persistent chat history (localStorage, no account needed)
- Markdown responses with syntax-highlighted code blocks and a copy button
- Live backend status indicator (online, warming up, offline) with device info
- Model loads in the background so the API starts instantly
- Works on any GPU (AMD, Intel, Nvidia) via Vulkan, or CPU fallback
- Mobile-friendly layout with a slide-out sidebar

## Architecture

```
Browser (Nuxt 3 SPA)                FastAPI server (Python)
+---------------------+   HTTP    +--------------------------+
|  Chat UI            | --------> |  POST /api/chat          |
|  localStorage       | <-------- |  GET  /api/health        |
|  markdown renderer  |   JSON    |  Phi-3-mini (GGUF)       |
+---------------------+           |  llama.cpp + Vulkan/CPU  |
                                  +--------------------------+
```

## Project structure

```
arcchat/
├── backend/
│   ├── main.py              FastAPI app, routes, validation
│   ├── model_handler.py     llama.cpp loader, GPU/CPU detection, generation
│   ├── requirements.txt
│   ├── Dockerfile           For HF Spaces / Render (CPU build)
│   └── .env.example
├── frontend/
│   ├── app.vue              Layout, message list, composer
│   ├── components/
│   │   ├── ChatSidebar.vue
│   │   ├── ChatMessage.vue
│   │   ├── ChatInput.vue
│   │   └── TypingIndicator.vue
│   ├── composables/useChats.ts   State + localStorage + API calls
│   ├── utils/markdown.ts         marked + highlight.js + DOMPurify
│   ├── assets/css/main.css
│   ├── nuxt.config.ts
│   ├── tailwind.config.ts
│   ├── package.json
│   └── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

## Prerequisites

- Python 3.10 to 3.12
- Node.js 18 or newer
- ~3 GB of free disk for the Q4 GGUF (first run downloads it)
- For GPU acceleration: see the relevant section below

## Backend setup

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env     # Linux/macOS: cp .env.example .env
```

That installs the **CPU build** of llama-cpp-python. The server will work right away. To get GPU acceleration, follow one of the sections below before running.

### GPU option A: Vulkan (AMD, Intel, Nvidia, anything modern)

This is the most portable GPU path. Works on Windows and Linux with AMD Radeon, Intel Arc, or Nvidia cards.

**Requirements on Windows:**
1. Latest GPU driver
2. [Vulkan SDK](https://vulkan.lunarg.com/sdk/home) (the runtime is bundled with most drivers; the SDK is needed to *build* the wheel)
3. [Visual Studio Build Tools](https://visualstudio.microsoft.com/downloads/) with the "Desktop development with C++" workload
4. [CMake](https://cmake.org/download/)

**Then build the wheel with Vulkan support:**

PowerShell:
```powershell
$env:CMAKE_ARGS = "-DGGML_VULKAN=on"
pip install llama-cpp-python --no-cache-dir --upgrade --force-reinstall
```

cmd.exe:
```cmd
set CMAKE_ARGS=-DGGML_VULKAN=on
pip install llama-cpp-python --no-cache-dir --upgrade --force-reinstall
```

The first install takes 5 to 15 minutes because it compiles llama.cpp from source. After it finishes, set `INFERENCE_BACKEND=gpu` in `.env` (or leave it on `auto`) and start the server. The health endpoint will report `device: GPU`.

### GPU option B: CUDA (Nvidia)

If you have an Nvidia card, prebuilt CUDA wheels are easier than Vulkan:

```bash
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu124
```

Replace `cu124` with `cu121`, `cu122`, `cu123`, or `cu125` to match your CUDA toolkit version.

### GPU option C: Metal (Apple Silicon)

Metal is enabled by default on macOS, no extra steps needed:

```bash
pip install llama-cpp-python
```

### GPU option D: ROCm / HIP (AMD on Linux)

```bash
CMAKE_ARGS="-DGGML_HIPBLAS=on" pip install llama-cpp-python --no-cache-dir --upgrade --force-reinstall
```

Requires the ROCm/HIP SDK installed. AMD's Windows HIP SDK is experimental for inference, Vulkan is more reliable on Windows.

### Run it

```bash
uvicorn main:app --reload --port 8000
```

The API is live immediately; the model downloads and loads in the background. Watch progress at `http://localhost:8000/api/health`. Once `ready: true`, the response also tells you which device is in use.

### Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `MODEL_REPO` | `microsoft/Phi-3-mini-4k-instruct-gguf` | Hugging Face repo |
| `MODEL_FILE` | `Phi-3-mini-4k-instruct-q4.gguf` | GGUF filename in that repo |
| `MODEL_PATH` | (empty) | Local GGUF path, overrides the two above |
| `INFERENCE_BACKEND` | `auto` | `auto`, `gpu`, or `cpu` |
| `N_GPU_LAYERS` | `-1` | Layers to offload to GPU (`-1` = all) |
| `N_CTX` | `4096` | Context window |
| `N_THREADS` | `0` | CPU threads (`0` = library default) |
| `CORS_ORIGINS` | `http://localhost:3000` | Allowed frontend origins, comma separated |
| `MAX_INPUT_TOKENS` | `3072` | Prompt budget before old turns are dropped |
| `SYSTEM_PROMPT` | built in | Default system prompt override |
| `PORT` | `8000` | Server port |

### Using other models

Any GGUF that llama.cpp supports will work. Some good choices:

```bash
# Llama 3.2 3B Instruct (Meta)
MODEL_REPO=bartowski/Llama-3.2-3B-Instruct-GGUF
MODEL_FILE=Llama-3.2-3B-Instruct-Q4_K_M.gguf

# Qwen 2.5 7B Instruct (Alibaba)
MODEL_REPO=bartowski/Qwen2.5-7B-Instruct-GGUF
MODEL_FILE=Qwen2.5-7B-Instruct-Q4_K_M.gguf

# Mistral 7B Instruct v0.3
MODEL_REPO=bartowski/Mistral-7B-Instruct-v0.3-GGUF
MODEL_FILE=Mistral-7B-Instruct-v0.3-Q4_K_M.gguf
```

If you switch models you may also want to change `chat_format` in `model_handler.py` (`"phi-3"` is the default; common alternatives are `"llama-3"`, `"chatml"`, `"mistral-instruct"`).

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. The frontend reads the backend URL from `NUXT_PUBLIC_API_BASE` (defaults to `http://localhost:8000`), so for local dev no config is needed.

## API reference

`POST /api/chat`

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Reword this politely: send me the file now",
    "history": [],
    "max_tokens": 256,
    "temperature": 0.7
  }'
```

Response:

```json
{
  "response": "Could you please send me the file when you get a chance?",
  "model": "microsoft/Phi-3-mini-4k-instruct-gguf/Phi-3-mini-4k-instruct-q4.gguf",
  "backend": "llama.cpp",
  "device": "GPU (all layers)",
  "latency_ms": 840,
  "completion_tokens": 14
}
```

`history` is a list of `{"role": "user" | "assistant", "content": "..."}` turns. `system_prompt` is optional. The endpoint returns `503` while the model is still loading and `500` if loading failed.

`GET /api/health` reports `ready`, `backend`, `device`, and any load error.

## Deployment

Cloud hosts rarely expose a usable GPU, so the deploy paths below all use CPU inference. Plenty fast for Phi-3-mini Q4.

### Frontend on Vercel

1. Push the repo to GitHub.
2. In Vercel, import the repo and set **Root Directory** to `frontend`. Nuxt is auto-detected.
3. Add an environment variable: `NUXT_PUBLIC_API_BASE=https://your-backend-url`.
4. Deploy.

### Backend on Hugging Face Spaces

1. Create a new Space, SDK type **Docker**.
2. Copy the contents of `backend/` into the Space repo.
3. Add this front matter to the Space's `README.md`:

   ```yaml
   ---
   title: ArcChat API
   sdk: docker
   app_port: 7860
   ---
   ```

4. Set `CORS_ORIGINS` to your Vercel URL in the Space settings (Variables).

### Backend on Render

1. New Web Service, root directory `backend`, environment **Python**.
2. Build command: `pip install -r requirements.txt`
3. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
4. Set `CORS_ORIGINS` to your frontend URL.
5. Pick a plan with at least 2 GB RAM.

## Troubleshooting

- **"Model is still loading"**: normal on first run, the GGUF (about 2.4 GB) is downloading. Check `/api/health`.
- **Vulkan build fails on Windows**: confirm CMake and Visual Studio Build Tools are on your PATH. Run `cmake --version` and `where cl.exe` to verify.
- **GPU not detected after Vulkan install**: run `python -c "from llama_cpp import llama_supports_gpu_offload; print(llama_supports_gpu_offload())"`. If False, the wheel was not built with GPU support, the env var was missed during install.
- **Frontend says backend offline**: confirm the API is on port 8000 and that the frontend origin is listed in `CORS_ORIGINS`.
- **Out of VRAM**: lower `N_GPU_LAYERS` (try 20, then 15, etc.) to offload fewer layers and keep the rest on CPU.

## License

MIT. See [LICENSE](LICENSE).
