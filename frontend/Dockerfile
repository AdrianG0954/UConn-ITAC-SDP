# Use Node 20 LTS
FROM node:20

WORKDIR /app

# Copies curr directory (frontend) to container
COPY . .

# Set working directory for frontend
WORKDIR /app/sdp_frontend

RUN npm install

EXPOSE 3000

# Use a shell script to echo and start the app
CMD ["sh", "-c", "echo '🚀 Next.js app running at http://localhost:3000' && npm run dev"]