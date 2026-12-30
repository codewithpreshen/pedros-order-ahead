// All calls to the server go through here, so errors are handled in one place.

const TIMEOUT_MS = 15000;

export class ApiError extends Error {
  constructor(message, status, fields = {}) {
    super(message);
    this.status = status; // 0 means we never got a proper answer.
    this.fields = fields; // For example { mobile: "Please enter ..." }.
  }
}

// True if one of these boxes already shows what is wrong, so that the page
// doesn't need to say it a second time.
export function isShownAtField(error, fieldNames) {
  return fieldNames.some((name) => error?.fields?.[name]);
}

export function getJson(path) {
  return send(path);
}

export function postJson(path, data) {
  return sendJson("POST", path, data);
}

export function putJson(path, data) {
  return sendJson("PUT", path, data);
}

function sendJson(method, path, data) {
  return send(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

async function send(path, options = {}) {
  let response;
  let body;
  try {
    response = await fetch(path, {
      ...options,
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    // 204 means the server is done and has nothing to send back.
    body = response.status === 204 ? null : await response.json();
  } catch {
    // No signal, too slow, or the reply was cut off or was not JSON.
    throw new ApiError("We couldn't reach the store. Check your connection.", 0);
  }

  if (response.ok) {
    return body;
  }
  if (Array.isArray(body.detail)) {
    // Our server's list of what is wrong with each field. See errors.py.
    const fields = {};
    for (const problem of body.detail) {
      fields[problem.field] = problem.message;
    }
    throw new ApiError("Please check your details.", response.status, fields);
  }
  throw new ApiError(body.detail ?? "Something went wrong.", response.status);
}
