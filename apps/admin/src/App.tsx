import { useEffect, useState } from "react";
import type { FormEvent } from "react";

interface Account {
  account_name: string;
  can_manage_users: boolean;
}

type Mode = "staff" | "owner";

/**
 * Story 2.1 sign-in. Helpers see account name + 6-digit code only; the owner
 * mode is a separate, deliberate form (password + optional code). This is the
 * one password prompt in the product, and it is never shown to staff.
 */
export default function App() {
  const [account, setAccount] = useState<Account | null>(null);
  const [checking, setChecking] = useState(true);
  const [mode, setMode] = useState<Mode>("staff");
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let alive = true;
    fetch("/api/auth/session", { credentials: "same-origin" })
      .then(async (response) => {
        if (!alive) return;
        if (response.ok) {
          const body = (await response.json()) as { account: Account };
          setAccount(body.account);
        }
      })
      .catch(() => {
        /* the login form is the fallback */
      })
      .finally(() => {
        if (alive) setChecking(false);
      });
    return () => {
      alive = false;
    };
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const response = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "same-origin",
        body: JSON.stringify({
          account_name: name,
          code: code || undefined,
          ...(mode === "owner" ? { password } : {}),
        }),
      });
      const body = (await response.json()) as {
        account?: Account;
        detail?: string;
      };
      if (!response.ok || !body.account) {
        setError(body.detail ?? "تعذّر تسجيل الدخول. حاول مرة أخرى.");
        return;
      }
      setAccount(body.account);
      setPassword("");
      setCode("");
    } catch {
      setError("تعذّر الاتصال بالخدمة. تحقّق من الشبكة وحاول مرة أخرى.");
    } finally {
      setBusy(false);
    }
  }

  async function logout() {
    await fetch("/api/auth/logout", {
      method: "POST",
      credentials: "same-origin",
    });
    setAccount(null);
    setMode("staff");
    setPassword("");
    setCode("");
  }

  if (checking) {
    return (
      <main className="mx-auto max-w-md p-6 pt-16">
        <p role="status" className="font-sans-ar text-body text-ink-muted">
          جارٍ التحقق من الجلسة…
        </p>
      </main>
    );
  }

  if (account) {
    return (
      <main className="mx-auto max-w-md p-6 pt-16">
        <h1 className="font-naskh text-h1 font-bold text-brand-900">
          أهلًا، {account.account_name}
        </h1>
        <p className="mt-2 font-sans-ar text-body text-ink-muted">
          {account.can_manage_users
            ? "لديك صلاحية إدارة حسابات الفريق."
            : "واجهة إدارة الكتب قيد التجهيز."}
        </p>
        <button
          type="button"
          onClick={logout}
          className="mt-6 min-h-14 border border-brand-700 px-5 font-sans-ar text-body font-semibold text-brand-700 hover:bg-brand-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus"
        >
          تسجيل الخروج
        </button>
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-md p-6 pt-16">
      <h1 className="font-naskh text-h1 font-bold text-brand-900">
        دخول فريق دار الأفق
      </h1>
      <p className="mt-2 font-sans-ar text-body text-ink-muted">
        أدخل اسم حسابك والرمز المكوّن من ستة أرقام من تطبيق Google
        Authenticator.
      </p>

      <form onSubmit={submit} className="mt-6 flex flex-col gap-4">
        <label className="flex flex-col gap-1 font-sans-ar text-label text-ink">
          اسم الحساب
          <input
            name="account_name"
            autoComplete="username"
            required
            value={name}
            onChange={(event) => setName(event.target.value)}
            className="min-h-14 w-full border border-frame bg-paper px-3 text-body text-ink"
          />
        </label>

        <label className="flex flex-col gap-1 font-sans-ar text-label text-ink">
          رمز التحقق
          <input
            name="code"
            inputMode="numeric"
            pattern="[0-9 ]*"
            autoComplete="one-time-code"
            maxLength={7}
            value={code}
            onChange={(event) => setCode(event.target.value)}
            className="min-h-14 w-full border border-frame bg-paper px-3 font-sans-latin text-body text-ink"
          />
        </label>

        {mode === "owner" && (
          <label className="flex flex-col gap-1 font-sans-ar text-label text-ink">
            كلمة مرور المالك
            <input
              name="password"
              type="password"
              autoComplete="current-password"
              maxLength={200}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="min-h-14 w-full border border-frame bg-paper px-3 text-body text-ink"
            />
          </label>
        )}

        {error && (
          <p role="alert" className="border border-stock-out p-3 font-sans-ar text-meta text-stock-out">
            {error}
          </p>
        )}

        <button
          type="submit"
          aria-busy={busy}
          className="min-h-14 border border-brand-700 bg-brand-700 px-5 font-sans-ar text-body font-semibold text-paper hover:bg-brand-900 disabled:opacity-60"
        >
          {busy ? "جارٍ الدخول…" : "دخول"}
        </button>
      </form>

      <button
        type="button"
        onClick={() => {
          setMode(mode === "owner" ? "staff" : "owner");
          setError(null);
        }}
        className="mt-4 min-h-11 font-sans-ar text-label text-brand-700 underline underline-offset-2"
      >
        {mode === "owner" ? "دخول الموظفين" : "دخول المالك"}
      </button>
    </main>
  );
}
