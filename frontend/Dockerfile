FROM node:22-alpine AS builder

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM nginxinc/nginx-unprivileged:alpine

ARG FRONTEND_PORT=9999
ENV FRONTEND_PORT=${FRONTEND_PORT}

COPY nginx.conf /etc/nginx/templates/default.conf.template
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE ${FRONTEND_PORT}

CMD ["nginx", "-g", "daemon off;"]
