#!/bin/bash
set -e

# Start eth-net-intelligence-api
cd /root/eth-net-intelligence-api
perl -pi -e "s/XXX/$(hostname)/g" app.json
pm2 start ./app.json

# Wait for stats reporter to start
sleep 3

# Initialize chain if not already initialized
if [ ! -f /root/.ethereum/devchain/geth/LOCK ]; then
    echo "Initializing genesis block..."
    geth --datadir=/root/.ethereum/devchain init /root/files/genesis.json
    sleep 2
fi


# Get bootstrap IP for eth nodes
if [ "$(hostname)" != "bootstrap" ]; then
    echo "Waiting for bootstrap DNS resolution..."
    
    # Wait for DNS resolution (30 tries, 2 seconds each = 60 seconds total)
    BOOTSTRAP_IP=""
    for i in {1..30}; do
        BOOTSTRAP_IP=$(getent hosts bootstrap 2>/dev/null | awk '{print $1}')
        if [ -n "$BOOTSTRAP_IP" ]; then
            echo "✓ Resolved bootstrap to IP: $BOOTSTRAP_IP (attempt $i/30)"
            # Replace XXX with bootstrap IP in arguments
            GETH_OPTS=${@/XXX/$BOOTSTRAP_IP}
            break
        fi
        echo "Attempt $i/30: Waiting for bootstrap DNS..."
        sleep 2
    done
    
    if [ -z "$BOOTSTRAP_IP" ]; then
        echo "❌ ERROR: Could not resolve 'bootstrap' after 60 seconds"
        echo "Check Docker networking. Bootstrap container may not be running."
        exit 1
    fi
else
    GETH_OPTS="$@"
fi

# Start Geth
echo "Starting Geth with options: $GETH_OPTS"
exec geth $GETH_OPTS
