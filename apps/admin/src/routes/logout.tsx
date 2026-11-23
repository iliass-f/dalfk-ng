import { redirect } from "react-router";

import { logoutAccount } from "../lib/api";

/**
 * Logout as a router action, so the shell's form needs no client JS state.
 * The cookie is cleared server-side first; then the login route is shown.
 */
export async function action() {
  try {
    await logoutAccount();
  } catch {
    // An already-expired session still lands the staff member on the login
    // route; failing here would only trap them in the admin shell.
  }
  return redirect("/login");
}

export async function loader() {
  return redirect("/books");
}
