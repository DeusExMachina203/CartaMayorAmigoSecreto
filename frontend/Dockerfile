# Etapa 1: construir el frontend
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json ./
RUN npm install --no-fund --no-audit
COPY . .
RUN npm run build

# Etapa 2: servir el build con Caddy (también hace de proxy a la API)
FROM caddy:2-alpine
COPY --from=build /app/dist /srv/frontend
COPY Caddyfile /etc/caddy/Caddyfile
