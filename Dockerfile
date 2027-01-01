FROM python:3.13-alpine AS builder
WORKDIR /src
COPY app/ .
RUN python -m venv --without-pip /venv && pip --python /venv/bin/python install -r requirements.txt .

FROM python:3.13-alpine
RUN apk upgrade --no-cache && pip uninstall -y pip && adduser -D -H lapak
COPY --from=builder /venv /venv
USER lapak
ENV PATH=/venv/bin:$PATH PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --retries=5 --start-period=20s CMD wget -qO- http://127.0.0.1:8000/health || exit 1
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "8", "shop.catalog:create_app()"]
