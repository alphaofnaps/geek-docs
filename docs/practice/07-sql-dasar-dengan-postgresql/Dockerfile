FROM node:24-alpine
WORKDIR /app
COPY package.json ./
RUN npm install --omit=dev
USER node
CMD ["node", "src/find-products.ts"]
