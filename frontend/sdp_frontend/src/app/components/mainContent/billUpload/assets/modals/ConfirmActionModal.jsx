"use client";

export default function ConfirmActionModal({
  open,
  title = "Confirm?",
  message = "Are you sure you want to confirm? Confirmations cannot be undone (unless you delete the bill).",
  confirmLabel = "Confirm",
  cancelLabel = "Cancel",
  onConfirm,
  onCancel,
  busy = false,
}) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-[10010] flex items-center justify-center bg-black/60 p-4">
      <div className="w-full max-w-md rounded-xl bg-white p-6 text-black shadow-lg">
        <h3 className="mb-3 text-lg font-semibold">{title}</h3>
        <p className="mb-6 text-sm text-black/70">{message}</p>

        <div className="flex items-center justify-end gap-3">
          <button
            type="button"
            disabled={busy}
            className="cursor-pointer rounded-md bg-zinc-200 px-4 py-2 text-sm disabled:cursor-not-allowed disabled:opacity-60"
            onClick={onCancel}
          >
            {cancelLabel}
          </button>
          <button
            type="button"
            disabled={busy}
            className={`rounded-md px-4 py-2 text-sm text-white ${
              busy
                ? "cursor-not-allowed bg-zinc-500 opacity-60"
                : "cursor-pointer bg-zinc-900 hover:bg-zinc-950"
            }`}
            onClick={onConfirm}
          >
            {busy ? "Confirming..." : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
