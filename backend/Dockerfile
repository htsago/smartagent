# Étape de base
FROM python:3.11-slim

# Crée le répertoire de travail
WORKDIR /app

# Environnement propre
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PATH="/usr/local/bin:$PATH"

# Dépendances système
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Création d’un utilisateur non-root
RUN useradd -m -u 1000 appuser

# Copie des dépendances Python
COPY requirements.txt .

# Installation des dépendances
RUN pip install --upgrade pip && \
    pip install -r requirements.txt && \
    pip install nemoguardrails==0.14.0

# Copie du code source avec droits pour l’utilisateur
COPY --chown=appuser:appuser . .

# Change d’utilisateur
USER appuser

# Exposition du port de l'API
EXPOSE 8000

# Commande de lancement de l'application
CMD ["uvicorn", "run_llm:app", "--host", "0.0.0.0", "--port", "8000"]
