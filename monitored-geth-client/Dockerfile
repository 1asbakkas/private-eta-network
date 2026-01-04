# Use a geth release that still supports mining flags (pin to pre-merge 1.10.x series)
# If you prefer a different version, change this tag accordingly.
FROM ethereum/client-go:v1.10.25

# Update Node.js to latest LTS
RUN apk add --update git bash nodejs npm perl
RUN npm install -g pm2
RUN cd /root &&\
    git clone https://github.com/cubedro/eth-net-intelligence-api &&\
    cd eth-net-intelligence-api &&\
    npm install &&\
    npm install -g pm2

ADD start.sh /root/start.sh
ADD app.json /root/eth-net-intelligence-api/app.json
RUN chmod +x /root/start.sh

# Remove ENTRYPOINT if present (let docker-compose handle it)
# ENTRYPOINT /root/start.sh