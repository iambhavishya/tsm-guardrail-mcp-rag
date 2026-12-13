# 1. Start with an official, lightweight Python 3.11 Linux image
FROM python:3.11-slim

# 2. Create and move into a folder named /app inside the container
WORKDIR /app

# 3. Copy only requirements.txt first and install Python packages
# (Doing this before copying .py files makes future rebuilds much faster)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Copy your Python scripts, synthetic incidents, and local ChromaDB index
COPY app.py itsm_mcp_server.py ui.py ./
COPY data/ ./data/
COPY chroma_kb_db/ ./chroma_kb_db/

# 5. Tell Docker that Streamlit listens on port 8501
EXPOSE 8501

# 6. The command that runs automatically when the container starts
CMD ["streamlit", "run", "ui.py", "--server.port=8501", "--server.address=0.0.0.0"]