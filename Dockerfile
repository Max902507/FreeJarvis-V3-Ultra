# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
# FreeJarvis 3 im Container (Linux). Start am bequemsten mit:  docker compose up -d   (siehe docker-compose.yml)
#
# Der Kern braucht nur Python. Deine Daten liegen außerhalb des Containers im Ordner ./daten (Volume).
# Jarvis läuft im Container als normaler Benutzer, nicht als root.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 JARVIS_PLUGINS=/plugins
RUN useradd --create-home --uid 1000 jarvis
WORKDIR /app
COPY jarvis/ /app/jarvis/
COPY web/ /app/web/
COPY LICENSE Rechtshinweis.txt README.md /app/
RUN mkdir -p /daten /plugins && chown jarvis:jarvis /daten /plugins
USER jarvis
VOLUME ["/daten", "/plugins"]
CMD ["python", "-m", "jarvis", "--kein-browser", "--daten", "/daten"]
