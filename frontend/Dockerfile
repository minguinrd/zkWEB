FROM node:24-alpine AS build
WORKDIR /srv
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
LABEL org.opencontainers.image.source=https://github.com/minguinrd/zkWEB \
      org.opencontainers.image.licenses=GPL-2.0-or-later
# "root" is the repository root, passed as an extra build context.
COPY --from=root LICENSE /LICENSE
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /srv/dist /usr/share/nginx/html
