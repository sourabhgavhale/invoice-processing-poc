sap.ui.define([
  "sap/ui/core/mvc/Controller",
  "sap/ui/model/json/JSONModel",
  "sap/m/MessageToast"
], function (Controller, JSONModel, MessageToast) {
  "use strict";

  // Backend API base for local POC (explicit host so UI served by CAP can call Python backend)
  const API_BASE = "http://localhost:8000/api/v1";

  return Controller.extend("app.invoices.webapp.controller.Main", {
    onInit: function () {
      const oModel = new JSONModel({
        files: [],
        suggestions: []
      });
      this.getView().setModel(oModel);

      // attach drag/drop handlers after view rendered
      this.getView().addEventDelegate({
        onAfterRendering: () => {
          const el = document.getElementById("dropzone");
          if (!el) return;
          el.addEventListener("dragover", (ev) => {
            ev.preventDefault();
            el.style.background = "#eef6ff";
          });
          el.addEventListener("dragleave", () => {
            el.style.background = "transparent";
          });
          el.addEventListener("drop", (ev) => {
            ev.preventDefault();
            el.style.background = "transparent";
            const files = Array.from(ev.dataTransfer.files || []);
            this._addFiles(files);
          });

          // allow clicking the dropzone to open file chooser
          el.addEventListener("click", () => this.onSelectFiles());
        }
      });
    },

    _addFiles: function (files) {
      const oModel = this.getView().getModel();
      const existing = oModel.getProperty("/files") || [];
      files.forEach((f) => {
        existing.push({ name: f.name, size: f.size, fileObj: f.name });
        // we don't serialize File objects into model, keep actual File objects on controller
      });
      oModel.setProperty("/files", existing);
      MessageToast.show(files.length + " file(s) added");
      // keep File objects attached to controller for upload
      this._files = (this._files || []).concat(files);
      console.debug("Files staged:", this._files);
    },

    onSelectFiles: function () {
      // create invisible input
      const input = document.createElement("input");
      input.type = "file";
      input.multiple = true;
      input.onchange = (e) => {
        const files = Array.from(e.target.files || []);
        this._addFiles(files);
      };
      input.click();
    },

    onUploadFiles: async function () {
      const files = this._files || [];
      if (!files.length) {
        MessageToast.show("No files selected");
        return;
      }
      const results = [];
      for (const f of files) {
        const fd = new FormData();
        fd.append("file", f, f.name);
        try {
          console.debug("Uploading file to", API_BASE + "/receipts/upload", f.name);
          const resp = await fetch(API_BASE + "/receipts/upload", {
            method: "POST",
            body: fd,
            mode: "cors"
          });
          if (!resp.ok) {
            const txt = await resp.text();
            MessageToast.show("Upload failed: " + resp.status);
            console.error("Upload failed", resp.status, txt);
            continue;
          }
          const data = await resp.json();
          results.push(data);
          console.debug("Upload response", data);
        } catch (err) {
          MessageToast.show("Upload error");
          console.error("Upload error", err);
        }
      }
      MessageToast.show("Uploaded " + results.length + " file(s)");
      // clear selected files
      this.getView().getModel().setProperty("/files", []);
      this._files = [];
    },

    onGetSuggestions: async function () {
      // For demo: call suggestions for last uploaded receipt if any
      // Ideally you would store returned receipt ids from upload. Here we'll call backend to list receipts and use the latest.
      try {
        console.debug("Fetching receipts list from", API_BASE + "/receipts/");
        const resp = await fetch(API_BASE + "/receipts/");
        if (!resp.ok) {
          const errText = await resp.text();
          MessageToast.show("Failed to list receipts");
          console.error("List receipts failed", resp.status, errText);
          return;
        }
        const list = await resp.json();
        const items = list.items || [];
        if (!items.length) {
          MessageToast.show("No receipts found. Upload first.");
          return;
        }
        // Using the most recent receipt (first item)
        const latest = items[0];
        console.debug("Latest receipt", latest);
        // call suggestions endpoint
        const sresp = await fetch(`${API_BASE}/receipts/${latest.id}/suggestions`);
        if (!sresp.ok) {
          const txt = await sresp.text();
          MessageToast.show("No suggestions");
          console.warn("Suggestions endpoint returned", sresp.status, txt);
          return;
        }
        const suggestions = await sresp.json();
        this.getView().getModel().setProperty("/suggestions", suggestions);
        MessageToast.show("Suggestions loaded: " + (suggestions.length || 0));
        console.debug("Suggestions loaded", suggestions);
      } catch (err) {
        console.error("Error fetching suggestions", err);
        MessageToast.show("Error fetching suggestions");
      }
    },

    onRefresh: function () {
      MessageToast.show("Refresh clicked");
      // simple refresh: clear and refetch suggestions
      this.getView().getModel().setProperty("/suggestions", []);
      this.onGetSuggestions();
    }
  });
});