/**
 * Thin `fetch` wrapper for JSON APIs: resolves `baseUrl`, merges auth headers, parses JSON.
 * On **401**, dispatches `auth-expired` on `window` so `GlobalDataProvider` can clear the session
 * (`suppressAuthExpired` skips this for endpoints that should not trigger a global logout).
 *
 * **Not axios:** `get` / `post` / etc. resolve to the **parsed response body** (`response.json()`),
 * not `{ data: body }`. Use `.data` only when the API schema actually has a `data` field
 * (e.g. `GetBillsResponse`, `JobAnalysisResponse`). Arrays and flat objects are returned as-is.
 */
export default class ApiClient {
  constructor({ baseUrl, defaultHeaders = {} }) {
    this.baseUrl = baseUrl;
    this.defaultHeaders = defaultHeaders;
  }

  buildUrl(path, queryParams = {}) {
    const url = new URL(path, this.baseUrl);

    Object.entries(queryParams).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        url.searchParams.append(key, value);
      }
    });

    return url.toString();
  }

  async request(
    method,
    path,
    {
      body,
      headers = {},
      queryParams = {},
      responseType = "json",
      suppressAuthExpired = false,
    } = {},
  ) {
    const url = this.buildUrl(path, queryParams);

    const response = await fetch(url, {
      method,
      headers: {
        "Content-Type": "application/json",
        ...this.defaultHeaders,
        ...headers,
      },
      body: body ? JSON.stringify(body) : undefined,
    });

    if (!response.ok) {
      const text = await response.text();
      if (
        response.status === 401 &&
        !suppressAuthExpired &&
        typeof window !== "undefined"
      ) {
        window.dispatchEvent(
          new CustomEvent("auth-expired", {
            detail: {
              status: response.status,
              message: text,
            },
          }),
        );
      }
      throw new Error(`API Error ${response.status}: ${text}`);
    }

    if (response.status === 204) return null;

    switch (responseType) {
      case "json":
        return await response.json();

      case "text":
        return await response.text();

      case "blob":
        return {
          data: await response.blob(),
          headers: response.headers,
        };

      case "arrayBuffer":
        return {
          data: await response.arrayBuffer(),
          headers: response.headers,
        };

      default:
        throw new Error(`Unsupported responseType: ${responseType}`);
    }
  }

  get(path, queryParams = {}, headers = {}, responseType = "json") {
    return this.request("GET", path, { queryParams, headers, responseType });
  }

  post(path, body = {}, headers = {}) {
    return this.request("POST", path, { body, headers });
  }

  put(path, body = {}, headers = {}) {
    return this.request("PUT", path, { body, headers });
  }

  patch(path, body = {}, headers = {}, options = {}) {
    return this.request("PATCH", path, { body, headers, ...options });
  }

  delete(path, headers = {}) {
    return this.request("DELETE", path, { headers });
  }
}
