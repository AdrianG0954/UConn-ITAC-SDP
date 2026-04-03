/** Values for Idempotency-Key on POST /jobs and POST /jobs/{id}/parse (server adds Redis key prefixes). */
function normalizeEmail(email) {
  if (email == null || email === "") return "";
  return String(email).trim().toLowerCase();
}

export function buildCreateJobIdempotencyKey(companyCode, email) {
  return `${normalizeEmail(email)}:${companyCode}`;
}

export function buildParseIdempotencyKey(jobId, email) {
  return `${normalizeEmail(email)}:${jobId}`;
}
