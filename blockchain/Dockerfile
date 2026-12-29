FROM node:22-slim

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY hardhat.config.js ./
COPY contracts ./contracts
COPY scripts ./scripts
COPY entrypoint.sh ./entrypoint.sh
RUN chmod +x ./entrypoint.sh && npx hardhat compile

EXPOSE 8545

ENTRYPOINT ["./entrypoint.sh"]
