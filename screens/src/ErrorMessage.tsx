import type { ReactNode } from "react";
import { RefusedError } from "./server";

/** What the user reads when something has failed (docs/10, "Errors"). With children, a screen says
 * it in its own words. */
export function ErrorMessage({ error, children }: { error?: unknown; children?: ReactNode }) {
  const refusal = error instanceof RefusedError ? error.refusal : undefined;
  return (
    <p role="alert" className="error">
      {children ?? refusal?.message ?? "Something went wrong. Try again"}
      {refusal?.code === "unavailable" && <small>Request {refusal.request_id}</small>}
    </p>
  );
}
