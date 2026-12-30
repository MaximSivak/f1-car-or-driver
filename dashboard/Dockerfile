FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# app.py, blocks/, shared/, assets/ and .streamlit/config.toml
COPY . .

EXPOSE 8501

# 0.0.0.0: listen on all interfaces of the container, so the port mapping in docker-compose works.
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501"]
