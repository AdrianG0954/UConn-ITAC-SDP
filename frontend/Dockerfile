# Use smaller image
FROM node:20-slim

# Set working directory
WORKDIR /app/sdp_frontend

# Copy only package files first (for caching)
COPY sdp_frontend/package*.json ./

# Install dependencies (cached unless package.json changes)
RUN npm ci

# Now copy the rest of the app
COPY sdp_frontend/ .

# Expose port
EXPOSE 3000

# Start app
CMD ["npm", "run", "dev"]