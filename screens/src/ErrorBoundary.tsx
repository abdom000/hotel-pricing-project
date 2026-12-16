import { Component, type ReactNode } from "react";
import { ErrorMessage } from "./ErrorMessage";

/** When a screen itself fails, React removes it and leaves an empty page. With this, the user sees
 * the message of docs/08, "Rules for all screens". */
export class ErrorBoundary extends Component<{ children: ReactNode }, { hasFailed: boolean }> {
  state = { hasFailed: false };

  static getDerivedStateFromError() {
    return { hasFailed: true };
  }

  render() {
    if (!this.state.hasFailed) return this.props.children;
    return (
      <main>
        <h1>Hotel pricing</h1>
        <ErrorMessage>
          Something went wrong.{" "}
          {/* The server may already have newer screens, so the whole page is loaded again. */}
          <button type="button" onClick={() => location.reload()}>
            Try again
          </button>
        </ErrorMessage>
      </main>
    );
  }
}
