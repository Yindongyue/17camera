FROM node:22-alpine

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci --omit=dev && npm cache clean --force

COPY . .

ENV NODE_ENV=production \
    PORT=8000 \
    STATE_DIR=/data

# 挂载持久卷到 /data，会员、帖子、评论等运行时写入才不会随容器重建丢失。
VOLUME /data

EXPOSE 8000

CMD ["node", "server.js"]
