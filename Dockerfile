# Reproducible environment for RSAKnacker benchmarks and tests.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Build toolchain for the native C++20 library.
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt requirements-dev.txt ./
RUN python -m pip install --no-cache-dir -r requirements-dev.txt

COPY . .

# Build the native C++20 library (optional at runtime, but expected for benchmarks).
RUN g++ -O3 -march=native -flto -funroll-loops -pthread -std=c++20 -shared -fPIC \
        -DBUILD_SHARED_LIB native/fast_factor.cpp -o native/libfast_factor.so

CMD ["python", "-m", "pytest", "-q"]
