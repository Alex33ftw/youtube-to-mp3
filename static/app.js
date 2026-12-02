const form = document.querySelector("#converter");
const button = form.querySelector("button");
const statusLine = document.querySelector("#status");
const download = document.querySelector("#download");
let audioUrl;

function resetResult() {
  if (audioUrl) URL.revokeObjectURL(audioUrl);
  audioUrl = undefined;
  download.hidden = true;
  download.removeAttribute("href");
  statusLine.textContent = "";
}

function filenameFrom(response) {
  const header = response.headers.get("Content-Disposition") || "";
  const unicode = header.match(/filename\*=UTF-8''([^;]+)/i);
  if (unicode) return decodeURIComponent(unicode[1]);
  const plain = header.match(/filename=(?:"([^"]+)"|([^;]+))/i);
  return plain ? (plain[1] || plain[2]).trim() : "audio.mp3";
}

form.addEventListener("input", resetResult);
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (button.disabled) return;
  resetResult();
  const payload = Object.fromEntries(new FormData(form));
  const controls = [...form.querySelectorAll("input, button")];
  controls.forEach(control => { control.disabled = true; });
  button.textContent = "Converting…";
  statusLine.dataset.kind = "busy";
  statusLine.textContent = "Retrieving audio and encoding your MP3…";
  try {
    const response = await fetch("/api/convert", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      throw new Error(data.error || "Conversion failed. Please try again.");
    }
    const filename = filenameFrom(response);
    audioUrl = URL.createObjectURL(await response.blob());
    download.href = audioUrl;
    download.download = filename;
    download.hidden = false;
    statusLine.textContent = filename + " is ready.";
    download.focus();
  } catch (error) {
    statusLine.dataset.kind = "error";
    statusLine.textContent = error instanceof TypeError ? "Lost the connection to Tape Deck. Check that the app is running and try again." : error.message;
  } finally {
    controls.forEach(control => { control.disabled = false; });
    button.textContent = "Convert to MP3";
  }
});
