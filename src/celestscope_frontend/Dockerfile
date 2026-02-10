# Stage 0, "build-stage", based on Node.js, to build and compile the frontend
FROM node:24-slim AS build-stage

WORKDIR /app

COPY package*.json /app/

RUN --mount=type=cache,target=/root/.npm \
    npm ci

COPY ./ /app/

ARG VITE_API_URL=${VITE_API_URL}
ARG VITE_ADMIN_EMAIL=${VITE_ADMIN_EMAIL}
ARG VITE_CONTACT_EMAIL=${VITE_CONTACT_EMAIL}
ARG GIT_HASH=${GIT_HASH}

ENV GIT_HASH=${GIT_HASH}

RUN npm run build


# Stage 1, based on Nginx, to have only the compiled app, ready for production with Nginx
FROM nginx:1

COPY --from=build-stage /app/dist/ /usr/share/nginx/html

COPY ./nginx.conf /etc/nginx/conf.d/default.conf
COPY ./nginx-backend-not-found.conf /etc/nginx/extra-conf.d/backend-not-found.conf
