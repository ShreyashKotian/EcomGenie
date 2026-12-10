import { useId, useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router";
import { SkBrandLogo } from "../components/SkBrandLogo";
import { useLogin, useRegister } from "../hooks/useAuth";
import { useSiteConfig } from "../hooks/useSiteConfig";
import { extractApiError } from "../lib/api";
import { resolveSafeInternalRedirect } from "../lib/sanitize";
import { useAuthStore } from "../stores/authStore";
import { useGuestCartStore } from "../stores/guestCartStore";

export interface AuthPageProps {
  mode: "login" | "register";
}

export function AuthPage({ mode }: AuthPageProps) {
  const isLogin = mode === "login";
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const nextPath = resolveSafeInternalRedirect(
    searchParams.get("next"),
    "/shop"
  );

  const accessToken = useAuthStore((state) => state.accessToken);
  const guestItemCount = useGuestCartStore((state) => state.items.length);
  const { config } = useSiteConfig();
  const brandName = config.brand_name.trim() || "SK";

  const loginMutation = useLogin();
  const registerMutation = useRegister();

  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string[]>>({});

  const emailId = useId();
  const usernameId = useId();
  const usernameHintId = useId();
  const phoneId = useId();
  const phoneHintId = useId();
  const passwordId = useId();
  const passwordHintId = useId();

  if (accessToken) {
    return <Navigate to={nextPath} replace />;
  }

  const isPending = loginMutation.isPending || registerMutation.isPending;

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);
    setFieldErrors({});

    try {
      if (isLogin) {
        await loginMutation.mutateAsync({
          email: email.trim(),
          password,
        });
      } else {
        await registerMutation.mutateAsync({
          email: email.trim(),
          username: username.trim(),
          password,
          ...(phone.trim() ? { phone: phone.trim() } : {}),
        });
      }
      void navigate(nextPath, { replace: true });
    } catch (err) {
      const normalized = extractApiError(
        err,
        isLogin
          ? "Unable to sign in. Please verify your email and password."
          : "Unable to create account. Please review the highlighted fields."
      );
      setFormError(normalized.message);
      setFieldErrors(normalized.fields);
    }
  };

  const nextQuerySuffix = searchParams.get("next")
    ? `?next=${encodeURIComponent(nextPath)}`
    : "";

  return (
    <div className="container">
      <div className="auth-wrapper">
        <div className="surface-card">
          <Link
            to="/"
            className="auth-brand-link"
            aria-label={`${brandName} Home`}
          >
            <SkBrandLogo
              size={34}
              monogram={config.logo_text}
              brandName={brandName}
              logoUrl={config.logo_url}
              primaryColor={config.primary_color}
              accentColor={config.accent_color}
            />
          </Link>
          <h1 style={{ margin: "0 0 0.4rem", fontSize: "1.65rem" }}>
            {isLogin
              ? `Sign in to ${brandName}`
              : `Create your ${brandName} account`}
          </h1>
          <p
            style={{
              margin: "0 0 1.25rem",
              color: "var(--text-secondary)",
              fontSize: "0.925rem",
            }}
          >
            {isLogin
              ? "Access your saved cart and orders."
              : "Register for fast checkout and order tracking."}
          </p>

          {guestItemCount > 0 ? (
            <div className="alert alert-info" style={{ marginBottom: "1.1rem" }}>
              Your {guestItemCount} guest cart item
              {guestItemCount === 1 ? "" : "s"} will be merged automatically upon{" "}
              {isLogin ? "sign in" : "registration"}.
            </div>
          ) : null}

          {formError ? (
            <div
              className="alert alert-error"
              role="alert"
              style={{ marginBottom: "1.1rem" }}
            >
              {formError}
            </div>
          ) : null}

          <form className="auth-form" onSubmit={(e) => void handleSubmit(e)}>
            <div className="field-group">
              <label htmlFor={emailId} className="field-label">
                Email Address
              </label>
              <input
                id={emailId}
                name="email"
                type="email"
                className="field-input"
                autoComplete="email"
                spellCheck={false}
                required
                aria-invalid={Boolean(fieldErrors.email)}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
              {fieldErrors.email ? (
                <p className="field-error">{fieldErrors.email.join(" ")}</p>
              ) : null}
            </div>

            {!isLogin ? (
              <>
                <div className="field-group">
                  <label htmlFor={usernameId} className="field-label">
                    Username
                  </label>
                  <p id={usernameHintId} className="field-hint">
                    Letters, digits, or underscores (3–30 characters).
                  </p>
                  <input
                    id={usernameId}
                    name="username"
                    type="text"
                    className="field-input"
                    autoComplete="username"
                    spellCheck={false}
                    aria-describedby={usernameHintId}
                    aria-invalid={Boolean(fieldErrors.username)}
                    required
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                  />
                  {fieldErrors.username ? (
                    <p className="field-error">{fieldErrors.username.join(" ")}</p>
                  ) : null}
                </div>

                <div className="field-group">
                  <label htmlFor={phoneId} className="field-label">
                    Mobile Number (Optional)
                  </label>
                  <p id={phoneHintId} className="field-hint">
                    10-digit Indian mobile or +91 format for delivery updates.
                  </p>
                  <input
                    id={phoneId}
                    name="phone"
                    type="tel"
                    className="field-input"
                    autoComplete="tel"
                    aria-describedby={phoneHintId}
                    aria-invalid={Boolean(fieldErrors.phone)}
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                  />
                  {fieldErrors.phone ? (
                    <p className="field-error">{fieldErrors.phone.join(" ")}</p>
                  ) : null}
                </div>
              </>
            ) : null}

            <div className="field-group">
              <label htmlFor={passwordId} className="field-label">
                Password
              </label>
              {!isLogin ? (
                <p id={passwordHintId} className="field-hint">
                  Use at least 8 characters with letters and numbers.
                </p>
              ) : null}
              <input
                id={passwordId}
                name="password"
                type="password"
                className="field-input"
                autoComplete={isLogin ? "current-password" : "new-password"}
                aria-describedby={!isLogin ? passwordHintId : undefined}
                aria-invalid={Boolean(fieldErrors.password)}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
              {fieldErrors.password ? (
                <p className="field-error">{fieldErrors.password.join(" ")}</p>
              ) : null}
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={isPending}
            >
              {isPending
                ? isLogin
                  ? "Signing in..."
                  : "Creating account..."
                : isLogin
                  ? "Sign In"
                  : "Create Account"}
            </button>
          </form>

          <p
            style={{
              marginTop: "1.25rem",
              marginBottom: 0,
              textAlign: "center",
              fontSize: "0.9rem",
              color: "var(--text-secondary)",
            }}
          >
            {isLogin ? (
              <>
                New to {brandName}?{" "}
                <Link to={`/register${nextQuerySuffix}`} className="text-link">
                  Create an account
                </Link>
              </>
            ) : (
              <>
                Already have an account?{" "}
                <Link to={`/login${nextQuerySuffix}`} className="text-link">
                  Sign in
                </Link>
              </>
            )}
          </p>
        </div>
      </div>
    </div>
  );
}
