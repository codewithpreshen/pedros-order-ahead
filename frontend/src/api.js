// All calls to the server go through here, so errors are handled in one place.

const TIMEOUT_MS = 15000;

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status; // 0 means we never got an answer.
  }
}

export async function getJson(path) {
  let response;
  let body;
  try {
    response = await fetch(path, { signal: AbortSignal.timeout(TIMEOUT_MS) });
    body = await response.json();
  } catch {
    // No signal, too slow, or the reply was cut off or was not JSON.
    throw new ApiError("We couldn't reach the store. Check your connection.", 0);
  }

  if (!response.ok) {
    // Our own errors are plain text. Validation errors are a list, which is
    // not something to show a customer.
    const message =
      typeof body.detail === "string" ? body.detail : "Something went wrong.";
    throw new ApiError(message, response.status);
  }
  return body;
}
