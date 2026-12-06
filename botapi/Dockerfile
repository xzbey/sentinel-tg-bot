FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y make git zlib1g-dev libssl-dev gperf cmake g++ \
    && rm -rf /var/lib/apt/lists/*
RUN git clone --recursive https://github.com/tdlib/telegram-bot-api.git /src \
    && mkdir /src/build && cd /src/build \
    && cmake -DCMAKE_BUILD_TYPE=Release .. \
    && cmake --build . --target install