FROM node:18-slim

# Install Playwright dependencies
RUN apt-get update && apt-get install -y \
    wget \
    ca-certificates \
    fonts-liberation \
    libasound2 \
    libatk-bridge2.0-0 \
    libatk1.0-0 \
    libcups2 \
    libdbus-1-3 \
    libdrm2 \
    libgbm1 \
    libgtk-3-0 \
    libnspr4 \
    libnss3 \
    libxcomposite1 \
    libxdamage1 \
    libxrandr2 \
    xdg-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install MCP Playwright server
RUN npm init -y && \
    npm install playwright

# Install browsers
RUN npx playwright install chromium

COPY mcp-playwright-server.js .

HEALTHCHECK CMD curl -f http://localhost:3000/health || exit 1

CMD ["node", "mcp-playwright-server.js"]
