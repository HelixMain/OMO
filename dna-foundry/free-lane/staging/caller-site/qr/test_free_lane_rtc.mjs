import assert from "node:assert/strict";
import test from "node:test";
import { createReconnect, nextDelayMs, summarizeStats } from "./free-lane-rtc.js";

test("reconnect backs off and then resets", () => {
  assert.equal(nextDelayMs(0), 250);
  assert.equal(nextDelayMs(1), 500);
  assert.equal(nextDelayMs(8), 8000);
  const link = createReconnect();
  assert.equal(link.onDisconnect(), 250);
  assert.equal(link.state, "reconnecting");
  assert.equal(link.onDisconnect(), 500);
  link.onOpen();
  assert.equal(link.state, "open");
  assert.equal(link.attempt, 0);
});

test("stats sum inbound audio and ignore other rows", () => {
  const stats = summarizeStats([
    { type: "inbound-rtp", bytesReceived: 100, packetsLost: 1, packetsReceived: 9 },
    { type: "inbound-rtp", bytesReceived: 50, packetsLost: 0, packetsReceived: 10 },
    { type: "candidate-pair", bytesReceived: 999 },
  ]);
  assert.equal(stats.bytesReceived, 150);
  assert.equal(stats.packetsLost, 1);
  assert.equal(stats.packetsReceived, 19);
  assert.ok(Math.abs(stats.lossRatio - 1 / 20) < 1e-9);
});
