import { useEffect, useState } from "react";
import { getSession, type Role } from "./server";

// Almost empty: the sign-in and the menu come in phase 9 of plans/price-calendar.md.
export function App() {
  // Nothing while the server has not answered yet, and null when nobody is signed in.
  const [role, setRole] = useState<Role | null>();
  useEffect(() => {
    getSession().then(
      ({ role }) => setRole(role),
      () => setRole(null),
    );
  }, []);
  return (
    <main aria-busy={role === undefined}>
      <h1>Hotel pricing</h1>
    </main>
  );
}
