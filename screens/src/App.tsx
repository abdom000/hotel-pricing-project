import { type ReactNode, useCallback, useEffect, useState } from "react";
import { Calendar } from "./Calendar";
import { ErrorMessage } from "./ErrorMessage";
import { SignIn } from "./SignIn";
import { getSession, isRefused, type Role, signOut } from "./server";

// Who uses the page. "unknown" as long as the server has not answered.
type Session = "unknown" | "none" | Role;

// docs/07: where the sign-in leads to
const FIRST_SCREEN: Record<Role, string> = { manager: "/calendar", administrator: "/" };

export function App() {
  const [session, setSession] = useState<Session>("unknown");
  const [error, setError] = useState<unknown>();
  const [path, setPath] = useState(location.pathname);

  const moveTo = useCallback((path: string) => {
    history.replaceState(null, "", path);
    setPath(path);
  }, []);

  const askWhoIsSignedIn = useCallback(async () => {
    setSession("unknown");
    setError(undefined);
    try {
      const { role } = await getSession();
      if (location.pathname === "/") moveTo(FIRST_SCREEN[role]);
      setSession(role);
    } catch (error) {
      if (isRefused(error, "not_signed_in")) setSession("none");
      else setError(error);
    }
  }, [moveTo]);

  useEffect(() => {
    askWhoIsSignedIn();
    // With the button Back, a browser can show a page again exactly as it was, although the user
    // has signed out since then.
    const showAgain = ({ persisted }: PageTransitionEvent) => {
      if (persisted) askWhoIsSignedIn();
    };
    addEventListener("pageshow", showAgain);
    return () => removeEventListener("pageshow", showAgain);
  }, [askWhoIsSignedIn]);

  // The address stays, so after a new sign-in the manager is back at the same room type.
  const showSignIn = useCallback(() => setSession("none"), []);

  function enter(role: Role) {
    if (path !== FIRST_SCREEN[role]) moveTo(FIRST_SCREEN[role]);
    setSession(role);
  }

  function leave() {
    moveTo("/");
    showSignIn();
  }

  if (session === "unknown") {
    return (
      <main className="start" aria-busy={error === undefined}>
        <h1>Hotel pricing</h1>
        {error !== undefined && (
          <ErrorMessage error={error}>
            Something went wrong.{" "}
            <button type="button" onClick={askWhoIsSignedIn}>
              Try again
            </button>
          </ErrorMessage>
        )}
      </main>
    );
  }
  if (session === "none") return <SignIn onSignedIn={enter} />;
  return (
    <>
      <Menu role={session} onSignedOut={leave} />
      <main>{screenAt(path, session, showSignIn)}</main>
    </>
  );
}

/** docs/08, "Rules for all screens". The server checks the role again for everything it shows. */
function screenAt(path: string, role: Role, onSessionEnded: () => void): ReactNode {
  if (path === "/calendar") {
    if (role !== "manager") return <h1>You are not allowed to see this page</h1>;
    return <Calendar onSessionEnded={onSessionEnded} />;
  }
  if (path === "/") return <h1>This part is not built yet</h1>;
  return <h1>This page does not exist</h1>;
}

/** docs/07, "Menu", without the screens that are not built yet. */
function Menu({ role, onSignedOut }: { role: Role; onSignedOut: () => void }) {
  const [leaving, setLeaving] = useState(false);
  const [error, setError] = useState<unknown>();

  async function leave() {
    setLeaving(true);
    setError(undefined);
    try {
      await signOut();
      onSignedOut();
    } catch (error) {
      if (isRefused(error, "not_signed_in")) return onSignedOut();
      // The session still works, so the user must not believe that it has ended.
      setError(error);
      setLeaving(false);
    }
  }

  return (
    <header>
      <a href="/" className="name">
        Hotel pricing
      </a>
      <nav>
        {role === "manager" && <a href="/calendar">Calendar</a>}
        <button type="button" disabled={leaving} onClick={leave}>
          Sign out
        </button>
      </nav>
      {error !== undefined && <ErrorMessage error={error} />}
    </header>
  );
}
