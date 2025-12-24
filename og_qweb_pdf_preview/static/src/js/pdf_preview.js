/** @odoo-module */

import { Dialog } from "@web/core/dialog/dialog";
import { _lt } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
const { useEffect, useState } = owl;

export class PdfPreviewDialog extends Dialog {
    setup() {
        super.setup();
        this.state = useState({ blobUrl: null });

        useEffect(() => {
            const modalEl = document.querySelector(":not(.o_inactive_modal).o_dialog");
            if (!modalEl) return;

            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 30000);

            const modalBody = modalEl.querySelector(".modal-body");
            const modalFooter = modalEl.querySelector(".modal-footer");
            if (!modalBody) return;

            // Show loading spinner
            const loadingIndicator = document.createElement("div");
            loadingIndicator.style.cssText = `
                display:flex; justify-content:center; align-items:center;
                min-height:550px; flex-direction:column; gap:1rem;
            `;
            loadingIndicator.innerHTML = `
                <style>
                    .pdf-loader {
                        border: 5px solid #f3f3f3;
                        border-top: 5px solid #777;
                        border-radius: 50%;
                        width: 50px;
                        height: 50px;
                        animation: pdf-spin 1s linear infinite;
                    }
                    @keyframes pdf-spin {
                        0% { transform: rotate(0deg); }
                        100% { transform: rotate(360deg); }
                    }
                </style>
                <div class="pdf-loader"></div>
                <p>Generating Report...</p>
            `;
            modalBody.innerHTML = "";
            modalBody.append(loadingIndicator);

            // Fetch PDF
            fetch(this.props.srcurl, { signal: controller.signal })
                .then((response) => {
                    if (!response.ok) throw new Error("Network error while fetching PDF.");
                    return response.blob();
                })
                .then((blob) => {
                    if (blob.type !== "application/pdf") {
                        throw new Error("The fetched file is not a valid PDF.");
                    }
                    const blobUrl = URL.createObjectURL(blob);
                    this.state.blobUrl = blobUrl;

                    const iframe = document.createElement("iframe");
                    iframe.style.width = "100%";
                    iframe.style.minHeight = "550px";
                    iframe.style.border = "none";
                    iframe.src = blobUrl;

                    modalBody.innerHTML = "";
                    modalBody.append(iframe);

                    // Add footer buttons
                    if (modalFooter) {
                        modalFooter.innerHTML = "";

                        const downloadButton = document.createElement("button");
                        downloadButton.className = "btn btn-primary";
                        downloadButton.innerText = _lt("Download");
                        downloadButton.onclick = () => this.download();

                        const closeButton = document.createElement("button");
                        closeButton.className = "btn btn-secondary";
                        closeButton.innerText = _lt("Close");
                        closeButton.onclick = () => this.props.close();

                        modalFooter.append(downloadButton, closeButton);
                    }
                })
                .catch((err) => {
                    const message =
                        err.name === "AbortError"
                            ? "Report generation is taking too long (over 30 seconds). Please try again."
                            : "Failed to load PDF preview. Check the server logs.";
                    modalBody.innerHTML = `
                        <div style="display:flex; justify-content:center; align-items:center;
                            min-height:550px; text-align:center; padding: 1rem;">
                            <p>${message}</p>
                        </div>
                    `;
                    if (modalFooter) {
                        modalFooter.innerHTML = "";
                        const closeButton = document.createElement("button");
                        closeButton.className = "btn btn-secondary";
                        closeButton.innerText = _lt("Close");
                        closeButton.onclick = () => this.props.close();
                        modalFooter.append(closeButton);
                    }
                })
                .finally(() => {
                    clearTimeout(timeoutId);
                });

            // ✅ Cleanup function
            return () => {
                clearTimeout(timeoutId);
                controller.abort();
                if (this.state.blobUrl) {
                    URL.revokeObjectURL(this.state.blobUrl);
                    this.state.blobUrl = null;
                }
            };
        });
    }

    download() {
        if (!this.state.blobUrl) return;

        const link = document.createElement("a");
        link.href = this.state.blobUrl;

        const rawName = this.props.downloadName || "report";
        const filename = `${rawName.replace(/[^a-z0-9_.-]+/gi, "_")}.pdf`;

        link.download = filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    }
}

PdfPreviewDialog.props = {
    ...Dialog.props,
    srcurl: { type: String },
    downloadName: { type: String, optional: true },
    close: Function,
};
delete PdfPreviewDialog.props.slots;

// -----------------------------
// Helper to build the PDF URL
// -----------------------------
function getReportUrl({ report_name, context, data }, env) {
    let url = `/report/pdf/${report_name}`;
    const actionContext = context || {};
    const ids = actionContext.active_ids || (actionContext.active_id ? [actionContext.active_id] : []);
    if (ids.length) url += `/${ids.join(",")}`;

    const params = {};
    if (data && JSON.stringify(data) !== "{}") params.options = JSON.stringify(data);
    const fullContext = { ...env.services.user.context, ...actionContext };
    params.context = JSON.stringify(fullContext);

    const queryString = new URLSearchParams(params).toString();
    if (queryString) url += `?${queryString}`;
    return url;
}

// -----------------------------
// Trigger Preview
// -----------------------------
async function _triggerPreview(action, options, env) {
    const url = getReportUrl(action, env);
    let downloadName = action.name || action.display_name || action.report_name;

    // ✅ Get record name for filename (like S0003)
    try {
        const activeModel = action.context.active_model;
        const activeId = action.context.active_id;

        if (activeModel && activeId) {
            const record = await env.services.orm.read(activeModel, [activeId], ["name"]);
            if (record?.[0]?.name) {
                downloadName = `${action.name}-${record[0].name}`;
            }
        }
    } catch (error) {
        console.warn("Could not fetch record name for report download:", error);
    }

    env.services.ui.block();
    try {
        env.services.dialog.add(PdfPreviewDialog, {
            srcurl: url,
            downloadName,
            header: true,
            footer: true,
            title: action.name || _lt("PDF Preview"),
            size: "lg",
            withBodyPadding: false,
        });
    } finally {
        env.services.ui.unblock();
    }

    const onClose = options.onClose;
    if (action.close_on_report_download) {
        return env.services.action.doAction({ type: "ir.actions.act_window_close" }, { onClose });
    } else if (onClose) {
        onClose();
    }
}

// -----------------------------
// Register handler
// -----------------------------
registry
    .category("ir.actions.report handlers")
    .add("og_pdf_preview_handler", async function (action, options, env) {
        if (action.report_type === "qweb-pdf") {
            await _triggerPreview(action, options, env);
            return true;
        }
        return false;
    });
