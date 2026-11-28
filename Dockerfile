FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE NOTICE ./
COPY bina_scraper ./bina_scraper
RUN pip install --no-cache-dir ".[api]"
EXPOSE 8000
ENTRYPOINT ["bina-scraper"]
CMD ["serve", "--host", "0.0.0.0", "--port", "8000"]
