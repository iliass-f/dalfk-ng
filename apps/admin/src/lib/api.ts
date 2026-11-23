/**
 * The admin's one HTTP door.
 *
 * Every failure the API can produce is already written for a staff member:
 * auth routes and validation use `{detail, code}`, the media pipeline uses
 * `{error: {code, message_ar, ...}}`. This module normalizes both into an
 * `ApiError` carrying the Arabic sentence, and the UI renders that sentence —
 * never a raw status code, a machine code, or a stack trace (Story 2.2).
 */

const NETWORK_MESSAGE = "تعذّر الاتصال بالخدمة. تحقّق من الشبكة وحاول مرة أخرى.";
const GENERIC_MESSAGE = "تعذّر إتمام الطلب. أعد المحاولة بعد لحظات.";

export class ApiError extends Error {
  /** Stable machine code for tests and logging; never shown to staff. */
  readonly code: string;
  /** HTTP status, or 0 when the request never reached the server. */
  readonly status: number;
  /** Server-marked form fields, ready for react-hook-form's setError. */
  readonly fields: Record<string, string>;
  /** The media pipeline's two-line failure, when it sent one. */
  readonly causeAr: string | null;
  readonly nextStepAr: string | null;

  constructor(
    messageAr: string,
    code: string,
    status: number,
    fields: Record<string, string> = {},
    details: { causeAr?: string | null; nextStepAr?: string | null } = {},
  ) {
    super(messageAr);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.fields = fields;
    this.causeAr = details.causeAr ?? null;
    this.nextStepAr = details.nextStepAr ?? null;
  }
}

interface NormalizedError {
  messageAr: string;
  code: string;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

/** Read the Arabic sentence out of either envelope shape. */
export function errorMessageFromPayload(payload: unknown): NormalizedError {
  if (isRecord(payload)) {
    if (isRecord(payload.error)) {
      const messageAr = payload.error.message_ar;
      if (typeof messageAr === "string" && messageAr.trim() !== "") {
        return {
          messageAr,
          code:
            typeof payload.error.code === "string"
              ? payload.error.code
              : "api_error",
        };
      }
    }
    if (typeof payload.detail === "string" && payload.detail.trim() !== "") {
      return {
        messageAr: payload.detail,
        code:
          typeof payload.code === "string" ? payload.code : "api_error",
      };
    }
    if (typeof payload.message_ar === "string" && payload.message_ar.trim() !== "") {
      return {
        messageAr: payload.message_ar,
        code:
          typeof payload.code === "string" ? payload.code : "api_error",
      };
    }
  }
  return { messageAr: GENERIC_MESSAGE, code: "api_error" };
}

/** Pull per-field server messages out of the editor's error envelope. */
export function fieldErrorsFromPayload(
  payload: unknown,
): Record<string, string> {
  if (!isRecord(payload) || !isRecord(payload.fields)) {
    return {};
  }
  const errors: Record<string, string> = {};
  for (const [field, message] of Object.entries(payload.fields)) {
    if (typeof message === "string" && message.trim() !== "") {
      errors[field] = message;
    }
  }
  return errors;
}

/** The media pipeline's cause/next-step pair (rendered as two lines). */
export function mediaErrorDetails(payload: unknown): {
  causeAr: string | null;
  nextStepAr: string | null;
} {
  if (!isRecord(payload) || !isRecord(payload.error)) {
    return { causeAr: null, nextStepAr: null };
  }
  return {
    causeAr:
      typeof payload.error.cause_ar === "string" ? payload.error.cause_ar : null,
    nextStepAr:
      typeof payload.error.next_step_ar === "string"
        ? payload.error.next_step_ar
        : null,
  };
}

async function readBody(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

export interface ApiFetchInit extends RequestInit {
  /** Return a plain-text body instead of JSON (not used by the admin yet). */
  raw?: never;
}

export async function apiFetch<T>(
  path: string,
  init: ApiFetchInit = {},
): Promise<T> {
  const headers = new Headers(init.headers);
  if (!headers.has("Accept")) headers.set("Accept", "application/json");

  let response: Response;
  try {
    response = await fetch(path, {
      credentials: "same-origin",
      ...init,
      headers,
    });
  } catch {
    throw new ApiError(NETWORK_MESSAGE, "network_error", 0);
  }

  if (!response.ok) {
    const payload = await readBody(response);
    const { messageAr, code } = errorMessageFromPayload(payload);
    throw new ApiError(
      messageAr,
      code,
      response.status,
      fieldErrorsFromPayload(payload),
      mediaErrorDetails(payload),
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export interface StaffAccount {
  account_name: string;
  can_manage_users: boolean;
}

export async function fetchSession(): Promise<StaffAccount> {
  const body = await apiFetch<{ account: StaffAccount }>("/api/auth/session");
  return body.account;
}

export async function loginAccount(input: {
  accountName: string;
  code?: string;
  password?: string;
}): Promise<StaffAccount> {
  const body = await apiFetch<{ account: StaffAccount }>("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      account_name: input.accountName,
      code: input.code || undefined,
      password: input.password || undefined,
    }),
  });
  return body.account;
}

export async function logoutAccount(): Promise<void> {
  await apiFetch<{ ok: boolean }>("/api/auth/logout", { method: "POST" });
}
