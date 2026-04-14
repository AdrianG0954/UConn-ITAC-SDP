"use client";

/**
 * One row in the job list table: opens the appropriate verify flow by status;
 * rename (PATCH /jobs/:id) and delete use modals; actions stopPropagation so the row isn’t clicked.
 */

import { useState } from "react";
import { PencilSquareIcon, TrashIcon } from "@heroicons/react/24/solid";

const TABLE_CELL =
  "col-span-2 flex min-w-0 items-center justify-center px-1 text-center";

const CARD_MODAL_BACKDROP =
  "fixed inset-0 z-50 flex items-center justify-center bg-black/20 text-black";

function CardModalBackdrop({ children }) {
  return (
    <div className={CARD_MODAL_BACKDROP} onClick={(e) => e.stopPropagation()}>
      {children}
    </div>
  );
}

export default function JobCard({
  setPopUpView,
  data,
  api,
  setSelectedJobId,
  setConfirmDeleteJobId,
  confirmDeleteJobId,
  refreshJobList,
}) {
  const [renameOpen, setRenameOpen] = useState(false);
  const [renameDraft, setRenameDraft] = useState("");
  const [renameSaving, setRenameSaving] = useState(false);

  /** Failed jobs: choose classification vs parse resume from whether any bill has parse output or errors. */
  async function determineFailedJobResumeView(jobId) {
    const groupedBills = (await api.get(`/jobs/${jobId}/bills`)).data || {};
    const billIds = Object.values(groupedBills).flat();

    if (billIds.length === 0) return "humanVerify1Resume";

    const billRecords = await Promise.all(
      billIds.map((billId) => api.get(`/bill/${billId}`)),
    );

    const hasParsedOutput = billRecords.some(
      (bill) =>
        Object.keys(bill?.parsed_bill || {}).length > 0 ||
        Boolean(bill?.error_message) ||
        bill?.status === "failed",
    );

    return hasParsedOutput ? "humanVerify2Resume" : "humanVerify1Resume";
  }

  async function deleteJob(jobId) {
    try {
      setPopUpView("loading");
      await api.delete(`/jobs/${jobId}`);
      setPopUpView("");
    } catch (error) {
      console.error("Failed to delete job:", error);
      alert("Failed to delete job, check console for details.");
      setPopUpView(null);
    }
  }

  async function saveRename() {
    const name = String(renameDraft ?? "").trim();
    if (!name) {
      alert("Job name cannot be empty.");
      return;
    }
    if (name === data.name) {
      setRenameOpen(false);
      return;
    }
    try {
      setRenameSaving(true);
      await api.patch(`/jobs/${data.job_id}`, { name });
      await refreshJobList?.();
      setRenameOpen(false);
    } catch (error) {
      console.error("Failed to rename job:", error);
      alert("Failed to rename job, check console for details.");
    } finally {
      setRenameSaving(false);
    }
  }

  async function progress() {
    try {
      if (data.status === "classified") {
        setSelectedJobId(data.job_id);
        setPopUpView("humanVerify1Resume");
        return;
      }

      if (data.status === "parsed") {
        setSelectedJobId(data.job_id);
        setPopUpView("humanVerify2Resume");
        return;
      }

      if (data.status === "analyzed") {
        setSelectedJobId(data.job_id);
        setPopUpView("analyzedResume");
        return;
      }

      if (data.status === "failed") {
        setSelectedJobId(data.job_id);
        setPopUpView("loading");
        const resumeView = await determineFailedJobResumeView(data.job_id);
        setPopUpView(resumeView);
        return;
      }
    } catch (error) {
      console.error("Failed to open job:", error);
      alert("Failed to open job, check console for details.");
      setPopUpView("");
    }
  }

  return (
    <div
      className="relative grid h-24 w-full cursor-pointer grid-cols-12 items-center gap-x-2 rounded-lg border-2 border-darker_foregrund px-0 hover:shadow-lg"
      onClick={() => progress()}
    >
      {confirmDeleteJobId === data.job_id && (
        <CardModalBackdrop>
          <div className="w-80 rounded-xl bg-white p-6 text-center shadow-lg">
            <p className="mb-6 text-sm">
              Are you sure you want to delete this job?
            </p>
            <h2 className="mb-4 text-lg font-bold">Job Name: {data.name}</h2>
            <div className="flex justify-between">
              <button
                type="button"
                className="cursor-pointer rounded bg-gray-300 px-4 py-2"
                onClick={() => setConfirmDeleteJobId(null)}
              >
                Cancel
              </button>
              <button
                type="button"
                className="z-10 cursor-pointer rounded bg-red-600 px-4 py-2 text-white"
                onClick={() => {
                  deleteJob(data.job_id);
                  setConfirmDeleteJobId(null);
                }}
              >
                Delete
              </button>
            </div>
          </div>
        </CardModalBackdrop>
      )}

      {renameOpen && (
        <CardModalBackdrop>
          <div className="w-full max-w-sm rounded-xl bg-white p-6 text-left shadow-lg">
            <h2 className="mb-1 text-lg font-bold">Rename job</h2>
            <p className="mb-4 text-sm text-black/70">
              Update how this job appears in your list.
            </p>
            <label
              className="mb-1 block text-sm font-medium"
              htmlFor={`rename-job-${data.job_id}`}
            >
              Job name
            </label>
            <input
              id={`rename-job-${data.job_id}`}
              type="text"
              className="mb-5 w-full rounded-lg border border-zinc-300 px-3 py-2 text-base text-black"
              value={renameDraft}
              disabled={renameSaving}
              onChange={(e) => setRenameDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") saveRename();
              }}
              autoFocus
            />
            <div className="flex justify-end gap-2">
              <button
                type="button"
                className="cursor-pointer rounded-lg bg-gray-200 px-4 py-2 text-sm font-medium text-black disabled:opacity-50"
                disabled={renameSaving}
                onClick={() => setRenameOpen(false)}
              >
                Cancel
              </button>
              <button
                type="button"
                className="cursor-pointer rounded-lg bg-darker_foregrund px-4 py-2 text-sm font-medium text-text_color disabled:opacity-50"
                disabled={renameSaving}
                onClick={saveRename}
              >
                {renameSaving ? "Saving…" : "Save"}
              </button>
            </div>
          </div>
        </CardModalBackdrop>
      )}

      <div className={TABLE_CELL}>
        <h1 className="truncate text-black">{data.name}</h1>
      </div>
      <div className={TABLE_CELL}>
        <h1 className="break-words text-sm text-black">
          {new Date(data.created_at).toLocaleString()}
        </h1>
      </div>
      <div className={TABLE_CELL}>
        <h1 className="break-words text-sm text-black">
          {new Date(data.updated_at).toLocaleString()}
        </h1>
      </div>
      <div className={TABLE_CELL}>
        <h1 className="truncate text-black">{data.company_code}</h1>
      </div>
      <div className={TABLE_CELL}>
        <h1 className="break-words capitalize text-black">{data.status}</h1>
      </div>
      <div className={`${TABLE_CELL} relative`}>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            className="rounded-2xl p-1.5 text-black/70 transition-colors hover:bg-black/5 hover:text-black"
            aria-label="Rename job"
            title="Rename job"
            onClick={(e) => {
              e.stopPropagation();
              setRenameDraft(data.name ?? "");
              setRenameOpen(true);
            }}
          >
            <PencilSquareIcon className="h-8 w-8" />
          </button>
          <button
            type="button"
            className="rounded-2xl p-1.5 text-red-600 transition-colors hover:bg-red-50"
            aria-label="Delete job"
            title="Delete job"
            onClick={(e) => {
              e.stopPropagation();
              setConfirmDeleteJobId(data.job_id);
            }}
          >
            <TrashIcon className="h-8 w-8" />
          </button>
        </div>
      </div>
    </div>
  );
}
