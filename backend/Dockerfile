# ArcChat backend image. Built for Hugging Face Spaces (Docker SDK) and Render.
# This image uses the CPU build of llama-cpp-python since cloud hosts rarely
# expose a usable GPU. For local GPU use, install llama-cpp-python with the
# appropriate backend flag instead (see README).

FROM python:3.11-slim

RUN useradd -m -u 1000 user
USER user
ENV PATH="/home/user/.local/bin:$PATH" \
    HF_HOME=/home/user/.cache/huggingface

WORKDIR /home/user/app

COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --user \
    --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu \
    -r requirements.txt

COPY --chown=user . .

EXPOSE 7860
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-7860}"]
