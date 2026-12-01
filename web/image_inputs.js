import { app } from "../../scripts/app.js";

function updateImages(node) {
  const number = (name) => name === "images" ? 1 : /^image_([2-9]|[1-5][0-9]|6[0-4])$/.test(name) ? Number(name.slice(6)) : 0;
  let last = 1;
  for (const input of node.inputs ?? []) {
    if (input.link != null) last = Math.max(last, number(input.name));
  }
  const count = Math.min(64, Math.max(2, last + 1));
  // Remove only unused image sockets, never VAE or converted widget inputs.
  for (let i = node.inputs.length - 1; i >= 0; i--) {
    const input = node.inputs[i];
    if (number(input.name) > count && input.link == null) node.removeInput(i);
  }
  for (let i = 2; i <= count; i++) {
    if (!node.inputs.some(input => input.name === `image_${i}`)) node.addInput(`image_${i}`, "IMAGE");
  }
  const first = node.inputs.find(input => input.name === "images");
  if (first) first.label = "image"; // Keep the original API name for saved workflows.
  const size = node.computeSize();
  node.setSize([Math.max(node.size[0], size[0]), size[1]]);
  node.setDirtyCanvas(true, true);
}

app.registerExtension({
  name: "BExplains.H3RefPacks.ImageInputs",
  beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData.name !== "BExplainsH3EncodeImages") return;
    for (const hook of ["onNodeCreated", "onConfigure", "onConnectionsChange"]) {
      const original = nodeType.prototype[hook];
      nodeType.prototype[hook] = function (...args) {
        const result = original?.apply(this, args);
        if (!this._imageInputsPending) {
          this._imageInputsPending = true;
          queueMicrotask(() => {
            try { updateImages(this); }
            finally { this._imageInputsPending = false; }
          });
        }
        return result;
      };
    }
  },
});
