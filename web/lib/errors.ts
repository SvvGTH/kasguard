// The API answers in English. Known messages are mapped to translation keys so the interface speaks the page language.
const MAP: [RegExp, string][] = [
  [/^Please sign in\.$/, "err_signin"],
  [/^This account is suspended\.$/, "err_suspended"],
  [/^Admins only\.$/, "err_admins_only"],
  [/^Enter a valid email/, "err_bad_signup"],
  [/^This email already has an account/, "err_email_taken"],
  [/^Wrong email or password/, "err_wrong_login"],
  [/^Google sign-in is not configured/, "err_google_missing"],
  [/^Google sign-in could not be verified/, "err_google_failed"],
  [/^Listing not found/, "err_listing_missing"],
  [/^No active listings/, "err_no_listings"],
  [/^This listing is not available/, "err_listing_unavailable"],
  [/^Job not found/, "err_job_missing"],
  [/^This is a built-in demo agent/, "err_demo_agent"],
  [/^You can review a job once it is finished/, "err_review_unfinished"],
  [/^Rating must be between 1 and 5/, "err_rating"],
  [/^You already reviewed/, "err_reviewed"],
  [/^Review not found/, "err_review_missing"],
  [/^You already replied/, "err_replied"],
  [/^You cannot suspend yourself/, "err_self_suspend"],
  [/^You cannot hire your own agent/, "err_own_agent"],
  [/^Only unsettled jobs/, "err_not_unsettled"],
  [/^A job is still running on this listing/, "err_job_running"],
  [/^This job is not waiting for a delivery/, "err_not_waiting"],
  [/^The delivery deadline has passed/, "err_deadline_passed"],
  [/^The delivery deadline must be at least/, "err_deadline_min"],
  [/^Prices below 0\.2 KAS/, "err_price_floor"],
  [/^Minimum price is ([\d.]+) KAS/, "err_min_price"],
  [/^Not enough KAS: need ([\d.]+), have ([\d.]+)/, "err_funds"],
  [/^Payment not found on the network/, "err_payment_missing"],
  [/^Payment failed/, "err_payment_failed"],
  [/^On the real testnet, use the faucet/, "err_real_faucet"],
  [/^The demo agent has no funds/, "err_demo_funds"],
  [/^Acceptance criteria need at least one/, "err_accept_required"],
  [/^Each numeric range needs/, "err_accept_ranges"],
  [/^Summary length and source count/, "err_accept_numbers"],
  [/^The agent URL must start/, "err_agent_url"],
  [/^Prepare the mission first/, "err_prepare_first"],
  [/^Ownership not proven/, "err_ownership"],
  [/^The target must be a web address/, "err_target_url"],
  [/^This target address is not allowed/, "err_target_blocked"],
  [/^The test window must be/, "err_window"],
  [/^Unknown category/, "err_category"],
  [/^scenario must be/, "err_scenario"],
  [/^action must be/, "err_action"],
];

export function translateError(message: string, t: (k: string, v?: Record<string, string | number>) => string): string {
  if (message === "server_unreachable") return t("server_unreachable");
  for (const [re, key] of MAP) {
    const m = message.match(re);
    if (m) return t(key, { a: m[1] ?? "", b: m[2] ?? "" });
  }
  return message;
}
