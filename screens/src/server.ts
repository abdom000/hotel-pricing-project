// Everything that the screens ask the server. The types of the answers are made from the server
// itself ("make types"), so a field that gets another name there is an error here (ADR-010).

import type { components, operations } from "../../generated/server";

export type Role = components["schemas"]["SessionRole"]["role"];
export type RoomType = components["schemas"]["RoomTypeAnswer"];
export type CalendarDay = components["schemas"]["CalendarDay"];
type Refusal = components["schemas"]["Refusal"];

type BodyOf<Name extends keyof operations> = operations[Name] extends {
  requestBody: { content: { "application/json": infer Body } };
}
  ? Body
  : undefined;

type AnswerOf<Name extends keyof operations> = operations[Name]["responses"] extends {
  200: { content: { "application/json": infer Answer } };
}
  ? Answer
  : undefined;

/** The server has answered, and the answer is no (docs/10, "Errors"). */
export class RefusedError extends Error {
  constructor(readonly refusal: Refusal) {
    super(refusal.code);
  }
}

export function isRefused(error: unknown, code: Refusal["code"]): boolean {
  return error instanceof RefusedError && error.refusal.code === code;
}

// The names of the operations are in docs/11.
export const getSession = () => ask<"get_session">("GET", "/api/session");
export const signIn = (body: BodyOf<"sign_in">) => ask<"sign_in">("POST", "/api/session", body);
export const signOut = () => ask<"sign_out">("DELETE", "/api/session");
export const listRoomTypes = () => ask<"list_room_types">("GET", "/api/room-types");
export const getCalendar = (roomTypeId: number) =>
  ask<"get_calendar">("GET", `/api/room-types/${roomTypeId}/calendar`);

/** Fails with a RefusedError, or with any other error when no answer of our server arrives. */
async function ask<Name extends keyof operations>(
  method: string,
  address: string,
  body?: BodyOf<Name>,
): Promise<AnswerOf<Name>> {
  const answer = await fetch(address, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (answer.status === 204) return undefined as AnswerOf<Name>;
  // This fails when the host shows a page of its own, for example while our server is stopped.
  const content = await answer.json();
  if (answer.ok) return content;
  if (content.request_id) throw new RefusedError(content);
  throw new Error("This is not an answer of our server");
}
