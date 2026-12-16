// Everything that the screens ask the server. The types of the answers are made from the server
// itself ("make types"), so a field that gets another name there is an error here (ADR-010).

import type { components, operations } from "../../generated/server";

export type Role = components["schemas"]["SessionRole"]["role"];
type Refusal = components["schemas"]["Refusal"];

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

// The names of the operations are in docs/11.
export const getSession = () => ask<"get_session">("GET", "/api/session");

/** Fails with a RefusedError, or with any other error when no answer of our server arrives. */
async function ask<Name extends keyof operations>(
  method: string,
  address: string,
): Promise<AnswerOf<Name>> {
  const answer = await fetch(address, { method });
  const content = await answer.json();
  if (!answer.ok) throw new RefusedError(content);
  return content;
}
