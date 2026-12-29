#!/bin/sh
set -e

npx hardhat node --hostname 0.0.0.0 --port 8545 &
NODE_PID=$!

# Attende che il nodo JSON-RPC sia pronto prima del deploy
node -e '
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  for (let i = 0; i < 60; i++) {
    try {
      const res = await fetch("http://127.0.0.1:8545", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ jsonrpc: "2.0", method: "eth_blockNumber", params: [], id: 1 }),
      });
      if (res.ok) process.exit(0);
    } catch {}
    await wait(500);
  }
  process.exit(1);
})();
'

npx hardhat run scripts/deploy.js --network localhost

wait "$NODE_PID"
