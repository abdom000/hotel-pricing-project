import { type FormEvent, useState } from "react";
import { ErrorMessage } from "./ErrorMessage";
import { RefusedError, type Role, signIn } from "./server";

/** SCR-1 in docs/08. The server checks the values, so its rules are written only once. */
export function SignIn({ onSignedIn }: { onSignedIn: (role: Role) => void }) {
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState<unknown>();

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    setChecking(true);
    setError(undefined);
    try {
      const { role } = await signIn({
        email: String(values.get("email")),
        password: String(values.get("password")),
      });
      onSignedIn(role);
    } catch (error) {
      setError(error);
      setChecking(false);
      const [wrong] = wrongFields(error);
      form.querySelector<HTMLInputElement>(`[name=${wrong?.name ?? "password"}]`)?.focus();
    }
  }

  const problems = Object.fromEntries(
    wrongFields(error).map(({ name, message }) => [name, message]),
  );
  return (
    <main className="sign-in">
      <h1>Hotel pricing</h1>
      {/* Without noValidate, the browser would show messages of its own, in its own language. */}
      <form onSubmit={submit} noValidate>
        <Field
          label="Email"
          name="email"
          type="email"
          autoComplete="username"
          problem={problems.email}
        />
        <Field
          label="Password"
          name="password"
          type="password"
          autoComplete="current-password"
          problem={problems.password}
        />
        {error !== undefined && <ErrorMessage error={error} />}
        <button type="submit" disabled={checking}>
          Sign in
        </button>
      </form>
    </main>
  );
}

function wrongFields(error: unknown) {
  return error instanceof RefusedError ? error.refusal.fields : [];
}

type FieldProps = {
  label: string;
  name: string;
  type: string;
  autoComplete: string;
  problem: string | undefined;
};

function Field({ label, name, type, autoComplete, problem }: FieldProps) {
  return (
    <div className="field">
      <label htmlFor={name}>{label}</label>
      <input
        id={name}
        name={name}
        type={type}
        autoComplete={autoComplete}
        aria-invalid={problem !== undefined}
        aria-describedby={`${name}-problem`}
      />
      <small id={`${name}-problem`} className="error">
        {problem}
      </small>
    </div>
  );
}
