# Assets Directory

## Purpose

All bill-upload UI that sits under [`billUploadHome.js`](../billUploadHome.js): upload step, classification and parsing human-verify flows, analysis modal and chart export, job row cards, shared modals, and helpers for PDF display in verify flows.

## Files

### `analysisPlot.jsx`

Renders usage/cost charts for the analysis step; loads Plotly from a CDN; layout differs for on-screen vs export (`analysisModalLogic.js` shares chart constants).

### `CollapsibleSection.jsx`

Expand/collapse wrapper used by sections in the bill upload flow.

### `ParseAdditionalContextSection.jsx`

Optional free-text context for parsing, persisted in `localStorage` (length-capped).

### `stages/`

Screen and modal flows for a single job through the pipeline.

- **`uploadFilesStageOne.jsx`** — First step after picking files: naming, optional context, submit to create the job.

- **`classificationHumanVerify.jsx`**, **`classificationEditForm.jsx`**, **`classificationVerifyResume.jsx`** — Human verify and edit for bill type / classification; resume when returning to an in-progress job.

- **`parsedHumanVerify.jsx`**, **`parsedEditForm.jsx`**, **`parsedVerifyResume.jsx`**, **`parsedEditForm/`** — Human verify and inline edits for parsed fields. `ParsedEditFormParts.jsx` and `parsedEditFormLogic.js` split UI from field logic.

- **`analyzedVerifyResume.jsx`** — Resume flow once a job reaches analyzed state.

- **`analysisModal.jsx`**, **`analysisModalSections.jsx`**, **`analysisModalLogic.js`** — Modal for post-analysis review; chart styling aligns with `analysisPlot.jsx`.

- **`viewJobPDF.jsx`** — Embedded PDF viewer for a job document.

### `cards/`

- **`JobCard.jsx`** — One job row: status, actions, entry points into verify modals and PDF view.

- **`PdfListItem.jsx`** — Row for a single PDF within a job.

### `verify/`

Shared layout for human-verify screens.

- **`HumanVerifyThreeColumnLayout.jsx`** / **`LeftVerifySidebar.jsx`** — Multi-column verify layout pieces.

- **`HumanVerifyResumeLoading.jsx`** — Loading state while resume/verify payloads load.

### `modals/`

- **`ConfirmActionModal.jsx`** — Generic confirmation (including destructive flows).

- **`HumanVerifyModalPortal.jsx`** — Portal host so human-verify layers sit above the main shell.

### `hooks/`

- **`useResumeHumanVerifyPayload.js`** — Loads and normalizes state when reopening a job for resume/human verify.

### `utils/`

- **`humanVerifyJobHelpers.js`** — Job/status helpers for verify flows.

- **`humanVerifyModalTokens.js`** — Keys/state for modal routing and persistence.

- **`humanVerifyPdfAttachment.js`** / **`humanVerifyPdfIframeSrc.js`** — Safe PDF URLs and iframe sources for verification.
