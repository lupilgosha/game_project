FROM python:3.13-slim

WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir --disable-pip-version-check -r requirements.txt
COPY game_localization/ game_localization/
COPY ["Assets/Localization/Game Shared Data.asset", "Assets/Localization/Game_en.asset", "Assets/Localization/Game_ru.asset", "Assets/Localization/"]

ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}
USER 10001:10001
EXPOSE 8000
CMD ["waitress-serve", "--listen=0.0.0.0:8000", "game_localization:app"]
