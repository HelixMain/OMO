import { createReconnect, summarizeStats } from "./free-lane-rtc.js";

const link = createReconnect();
const stats = summarizeStats([]);
const status = document.getElementById("rtc-status");
if (status) {
  status.textContent = "WebRTC helper loaded. State " + link.state + ". Loss " + stats.lossRatio + ". Nothing is dialed.";
}
