/**
 * Shared layout for classification + parsing human-verify modals.
 * Centered card that fits the viewport on phones, tablets, and desktops.
 */

/** Scrim + modest insets — keep a bit of room so the modal can be nearly full height */
export const OVERLAY =
  "human-verify-modal fixed inset-0 z-[200] flex min-h-0 items-center justify-center bg-black/45 p-2 sm:p-3 md:p-4";

/**
 * Tall by default so the PDF preview is not clipped; still capped for very short viewports.
 */
export const SHELL =
  "relative flex min-h-0 h-[min(96dvh,100dvh-0.75rem)] w-full max-w-[min(100vw-1.5rem,72rem)] flex-col gap-3 overflow-y-auto rounded-2xl lg:flex-row lg:gap-4 lg:overflow-hidden";

export const PANEL =
  "rounded-xl border border-darker_foregrund bg-foreground p-3 shadow-sm sm:p-4 md:p-5";

/** PDF preview column — extra flex + min height so the iframe keeps a large share of the modal */
export const PDF_COLUMN =
  "flex min-h-[min(48vh,28rem)] flex-[1.7] flex-col overflow-hidden lg:h-full lg:min-h-0 lg:basis-0 lg:grow";

/** Sidebar: capped width; slightly smaller flex so PDF column wins height in row layout */
export const SIDE_COLUMN =
  "flex min-h-0 w-full min-w-0 flex-1 flex-col gap-3 lg:max-w-md lg:flex-[1_1_36%] lg:basis-0 xl:max-w-lg";

export const STRIP_PDFS =
  "flex max-h-32 flex-row gap-3 overflow-x-auto pb-1 sm:max-h-36";

export const STRIP_BILLS =
  "flex max-h-28 flex-row gap-3 overflow-x-auto pb-1 sm:max-h-32";

export const TITLE_PDFS =
  "mb-2 text-xl font-bold tracking-tight text-text_color md:text-2xl";

export const TITLE_BILLS = "mb-2 text-lg font-bold text-text_color md:text-xl";

export const VERIFY_HEADER =
  "mb-3 flex shrink-0 flex-row items-center justify-between gap-3 border-b border-darker_foregrund pb-3";

export const VERIFY_TITLE =
  "text-xl font-semibold text-text_color md:text-2xl";

export const CONFIRM_BTN =
  "rounded-full px-5 py-2 text-sm font-semibold shadow-sm sm:px-6 sm:py-2.5 sm:text-base";

export const FORM_SCROLL =
  "min-h-0 min-w-0 flex-1 overflow-y-auto rounded-lg bg-background/55 p-4 text-base text-text_color sm:p-5";

export const CLOSE_BTN =
  "absolute right-2 top-2 z-10 rounded-full p-2 hover:bg-white/10 sm:right-3 sm:top-3";

export const PARSE_BTN =
  "absolute bottom-3 right-3 z-10 rounded-xl px-6 py-2.5 text-sm font-bold shadow-lg sm:bottom-4 sm:right-4 sm:px-8 sm:py-3 sm:text-base";

/** Placeholder while PDF blob URL is loading */
export const LOAD_BLOCK =
  "flex min-h-[min(48vh,28rem)] flex-1 items-center justify-center text-base text-text_color/70 lg:min-h-0";

/** Full-screen scrim while resume flow fetches job + bills */
export const RESUME_LOADING_OVERLAY =
  "absolute left-1/2 top-1/2 flex h-full w-full -translate-x-1/2 -translate-y-1/2 items-center justify-center bg-black/50";
