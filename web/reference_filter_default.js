import { app } from "../../scripts/app.js";

app.registerExtension({
  name: "BExplains.H3RefPacks.ReferenceFilterDefault",
  beforeRegisterNodeDef(nodeType, nodeData) {
    if (!["BExplainsH3RefPackConditioning", "BExplainsRefPackToH3", "BExplainsInspectRefPacks"].includes(nodeData.name)) return;
    const configured = nodeType.prototype.onConfigure;
    nodeType.prototype.onConfigure = function (info) {
      const result = configured?.apply(this, arguments);
      const widget = this.widgets?.find(w => w.name === "use_only_referenced");
      if (!widget) return result;
      const named = info?.widgets_values_named?.use_only_referenced;
      const widgets = (this.widgets ?? []).filter(w => w.options?.serialize !== false);
      const index = widgets.indexOf(widget);
      const positional = Array.isArray(info?.widgets_values) ? info.widgets_values[index] : undefined;
      // Old workflows have no saved value. Keep their complete conditioning.
      // Explicit settings in newer workflows always win over the new default.
      widget.value = typeof named === "boolean" ? named
        : typeof positional === "boolean" ? positional : false;
      return result;
    };
  },
});
