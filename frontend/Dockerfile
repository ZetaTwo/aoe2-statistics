# syntax=docker/dockerfile:1
# Built from the frontend directory: docker build frontend

FROM docker.io/library/node:26-alpine AS site
# Node 25+ no longer bundles corepack.
RUN npm install -g corepack && corepack enable
WORKDIR /src
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY . .
RUN pnpm build

FROM docker.io/library/caddy:2-alpine
COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=site /src/dist /srv
EXPOSE 80
