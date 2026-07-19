document.querySelector(".upload-form")?.addEventListener("submit", function () {
  const btn = this.querySelector("button");
  btn.disabled = true;
  btn.textContent = "Processing...";
});
