// Staging-only WebRTC helpers. They do not open a peer connection.

export function nextDelayMs(attempt) {
  const n = Number.isInteger(attempt) && attempt >= 0 ? attempt : 0;
  return Math.min(8000, 250 * 2 ** n);
}

export function summarizeStats(reports) {
  const rows = Array.isArray(reports) ? reports : [];
  let bytesReceived = 0;
  let packetsLost = 0;
  let packetsReceived = 0;
  for (const row of rows) {
    if (!row || row.type !== "inbound-rtp") continue;
    bytesReceived += Number(row.bytesReceived) || 0;
    packetsLost += Number(row.packetsLost) || 0;
    packetsReceived += Number(row.packetsReceived) || 0;
  }
  const total = packetsLost + packetsReceived;
  return {
    bytesReceived,
    packetsLost,
    packetsReceived,
    lossRatio: total === 0 ? 0 : packetsLost / total,
  };
}

export function createReconnect() {
  return {
    state: "idle",
    attempt: 0,
    onDisconnect() {
      const delay = nextDelayMs(this.attempt);
      this.attempt += 1;
      this.state = "reconnecting";
      return delay;
    },
    onOpen() {
      this.attempt = 0;
      this.state = "open";
    },
  };
}
