FROM node:20-slim

WORKDIR /app/sdp_frontend

COPY sdp_frontend/package*.json ./
RUN npm ci

COPY sdp_frontend/ .

# 👇 inject build-time env
ARG NEXT_PUBLIC_DOMAIN_NAME_URL
ENV NEXT_PUBLIC_DOMAIN_NAME_URL=$NEXT_PUBLIC_DOMAIN_NAME_URL

RUN npm run build

EXPOSE 3000

CMD ["npm", "run", "start"]