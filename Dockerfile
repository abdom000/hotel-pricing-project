# The website as one container: the server and the built screens (docs/09, "Two applications").
# The same container runs on a computer and on Amvera (ADR-012).

# First part: build the screens. Only the finished files get into the second part.
FROM node:26.0.0-slim AS screens
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev --no-fund --no-audit
COPY tsconfig.json vite.config.ts ./
COPY screens ./screens
RUN npx --no-install vite build --logLevel warn

# Second part: the website itself. It has no folder /data on purpose. That one comes from outside,
# otherwise the next deployment would delete the database (docs/11, "The container").
FROM python:3.11.15-slim-trixie
WORKDIR /app
COPY requirements.txt constraints.txt ./
RUN pip install --no-cache-dir --root-user-action=ignore -r requirements.txt -c constraints.txt
COPY server ./server
COPY data ./data
COPY start.sh ./
COPY --from=screens /app/dist ./dist
ENV PYTHONPATH=server
EXPOSE 8000
CMD ["sh", "start.sh"]
