# OpenJarvis 공식 이미지(openjarvis-base) 위에 Claude(Anthropic) SDK만 추가합니다.
# 공식 이미지는 'server' 기능만 설치되어 있어 Anthropic SDK가 빠져 있습니다.
# openjarvis-base 이미지는 setup.sh 가 OpenJarvis 공식 Dockerfile로 먼저 만듭니다.
ARG BASE_IMAGE=openjarvis-base:4138ca7
FROM ${BASE_IMAGE}

USER root
# 버전은 OpenJarvis uv.lock(4138ca7)에 고정된 값과 같게 맞춥니다.
RUN pip install --no-cache-dir "anthropic==1.12.1"
USER openjarvis
