FROM python:3.12-slim
WORKDIR /app
COPY commerce_margin.py decision_engine.py ./
USER 65532:65532
ENTRYPOINT ["python", "decision_engine.py"]
