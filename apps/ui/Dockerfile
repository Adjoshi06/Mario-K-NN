FROM node:20-alpine

WORKDIR /app
COPY apps/ui/package*.json ./
RUN npm install
COPY apps/ui .
RUN npm run build

CMD ["npm", "run", "preview", "--", "--host", "0.0.0.0", "--port", "5173"]