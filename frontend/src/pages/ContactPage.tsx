import { useId, useState, type FormEvent } from "react";
import { useSiteConfig, useSubmitContact } from "../hooks/useSiteConfig";
import { extractApiError } from "../lib/api";
import {
  formatTelHref,
  formatWhatsAppHref,
  isValidHttpsUrl,
} from "../lib/sanitize";

export function ContactPage() {
  const { config } = useSiteConfig();
  const submitContactMutation = useSubmitContact();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [subject, setSubject] = useState("");
  const [message, setMessage] = useState("");
  const [website, setWebsite] = useState("");

  const [formError, setFormError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string[]>>({});
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const fullNameId = useId();
  const emailId = useId();
  const phoneId = useId();
  const subjectId = useId();
  const messageId = useId();
  const websiteId = useId();

  const supportEmail =
    config.support_email.trim() || config.official_email.trim();
  const telHref = formatTelHref(config.support_phone);
  const waHref = formatWhatsAppHref(config.whatsapp_number);
  const showPhysicalLocation =
    !config.is_online_only &&
    Boolean(
      config.physical_address.trim() || isValidHttpsUrl(config.google_maps_url)
    );

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);
    setFieldErrors({});
    setSuccessMessage(null);

    const trimmedName = fullName.trim();
    const trimmedEmail = email.trim();
    const trimmedPhone = phone.trim();
    const trimmedSubject = subject.trim();
    const trimmedMessage = message.trim();

    const localErrors: Record<string, string[]> = {};
    if (!trimmedName) localErrors.full_name = ["Full name is required."];
    if (!trimmedEmail) localErrors.email = ["Email address is required."];
    if (!trimmedSubject) localErrors.subject = ["Subject is required."];
    if (!trimmedMessage) localErrors.message = ["Message is required."];

    if (Object.keys(localErrors).length > 0) {
      setFieldErrors(localErrors);
      setFormError("Please complete all required fields before submitting.");
      return;
    }

    try {
      const response = await submitContactMutation.mutateAsync({
        full_name: trimmedName,
        email: trimmedEmail,
        ...(trimmedPhone ? { phone: trimmedPhone } : {}),
        subject: trimmedSubject,
        message: trimmedMessage,
        website,
      });

      setSuccessMessage(
        response.message || "Thank you! Your inquiry has been received."
      );
      setFullName("");
      setEmail("");
      setPhone("");
      setSubject("");
      setMessage("");
      setWebsite("");
    } catch (err) {
      const normalized = extractApiError(
        err,
        "Unable to send your message right now. Please try again."
      );
      setFormError(normalized.message);
      setFieldErrors(normalized.fields);
    }
  };

  return (
    <div className="container">
      <section className="section-block" aria-labelledby="contact-heading">
        <span className="hero-eyebrow">Customer Support</span>
        <h1 id="contact-heading" className="hero-title" style={{ marginTop: "0.25rem" }}>
          Contact {config.brand_name.trim() || "SK"}
        </h1>
        <p className="hero-subtitle" style={{ marginBottom: 0 }}>
          Questions about sizing, orders, or products? Reach our team directly
          through the channels below.
        </p>
      </section>

      <div className="contact-layout">
        <aside className="surface-card contact-channels-card" aria-label="Direct contact channels">
          <h2 className="section-title" style={{ fontSize: "1.25rem", marginBottom: "1rem" }}>
            Support Channels
          </h2>

          <div className="contact-channel-list">
            {supportEmail ? (
              <div className="contact-channel-item">
                <span className="contact-channel-label">Email Support</span>
                <a href={`mailto:${supportEmail}`} className="text-link">
                  {supportEmail}
                </a>
              </div>
            ) : null}

            {telHref ? (
              <div className="contact-channel-item">
                <span className="contact-channel-label">Phone Support</span>
                <a href={telHref} className="text-link">
                  {config.support_phone}
                </a>
              </div>
            ) : null}

            {waHref ? (
              <div className="contact-channel-item">
                <span className="contact-channel-label">WhatsApp</span>
                <a
                  href={waHref}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn btn-outline btn-sm"
                  style={{ width: "fit-content" }}
                >
                  Chat on WhatsApp
                </a>
              </div>
            ) : null}

            {config.operating_hours.trim() ? (
              <div className="contact-channel-item">
                <span className="contact-channel-label">Operating Hours</span>
                <span>{config.operating_hours}</span>
                {config.support_hours_note.trim() ? (
                  <p className="field-hint">{config.support_hours_note}</p>
                ) : null}
              </div>
            ) : null}

            {showPhysicalLocation ? (
              <div className="contact-channel-item">
                <span className="contact-channel-label">Store Address</span>
                {config.physical_address.trim() ? (
                  <p style={{ margin: 0, color: "var(--text-secondary)" }}>
                    {config.physical_address}
                  </p>
                ) : null}
                {isValidHttpsUrl(config.google_maps_url) ? (
                  <a
                    href={config.google_maps_url.trim()}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-link"
                  >
                    View on Google Maps &rarr;
                  </a>
                ) : null}
              </div>
            ) : null}
          </div>
        </aside>

        <section className="surface-card" aria-labelledby="contact-form-heading">
          <h2
            id="contact-form-heading"
            className="section-title"
            style={{ fontSize: "1.25rem", marginBottom: "1rem" }}
          >
            Send a Message
          </h2>

          {config.enable_contact_form ? (
            <>
              {successMessage ? (
                <div
                  className="alert alert-success"
                  role="status"
                  style={{ marginBottom: "1rem" }}
                >
                  {successMessage}
                </div>
              ) : null}

              {formError ? (
                <div
                  className="alert alert-error"
                  role="alert"
                  style={{ marginBottom: "1rem" }}
                >
                  {formError}
                </div>
              ) : null}

              <form
                className="auth-form"
                onSubmit={(e) => void handleSubmit(e)}
                noValidate
              >
                <div className="field-group">
                  <label htmlFor={fullNameId} className="field-label">
                    Full Name
                  </label>
                  <input
                    id={fullNameId}
                    name="full_name"
                    type="text"
                    className="field-input"
                    autoComplete="name"
                    required
                    aria-invalid={Boolean(fieldErrors.full_name)}
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                  />
                  {fieldErrors.full_name ? (
                    <p className="field-error">
                      {fieldErrors.full_name.join(" ")}
                    </p>
                  ) : null}
                </div>

                <div className="checkout-form-grid">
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
                      <p className="field-error">
                        {fieldErrors.email.join(" ")}
                      </p>
                    ) : null}
                  </div>

                  <div className="field-group">
                    <label htmlFor={phoneId} className="field-label">
                      Phone Number (Optional)
                    </label>
                    <input
                      id={phoneId}
                      name="phone"
                      type="tel"
                      className="field-input"
                      autoComplete="tel"
                      aria-invalid={Boolean(fieldErrors.phone)}
                      value={phone}
                      onChange={(e) => setPhone(e.target.value)}
                    />
                    {fieldErrors.phone ? (
                      <p className="field-error">
                        {fieldErrors.phone.join(" ")}
                      </p>
                    ) : null}
                  </div>
                </div>

                <div className="field-group">
                  <label htmlFor={subjectId} className="field-label">
                    Subject
                  </label>
                  <input
                    id={subjectId}
                    name="subject"
                    type="text"
                    className="field-input"
                    required
                    aria-invalid={Boolean(fieldErrors.subject)}
                    value={subject}
                    onChange={(e) => setSubject(e.target.value)}
                  />
                  {fieldErrors.subject ? (
                    <p className="field-error">
                      {fieldErrors.subject.join(" ")}
                    </p>
                  ) : null}
                </div>

                <div className="field-group">
                  <label htmlFor={messageId} className="field-label">
                    Message
                  </label>
                  <textarea
                    id={messageId}
                    name="message"
                    rows={5}
                    className="field-input field-textarea"
                    required
                    aria-invalid={Boolean(fieldErrors.message)}
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                  />
                  {fieldErrors.message ? (
                    <p className="field-error">
                      {fieldErrors.message.join(" ")}
                    </p>
                  ) : null}
                </div>

                <div className="contact-honeypot" aria-hidden="true">
                  <label htmlFor={websiteId}>Website</label>
                  <input
                    id={websiteId}
                    name="website"
                    type="text"
                    tabIndex={-1}
                    autoComplete="off"
                    value={website}
                    onChange={(e) => setWebsite(e.target.value)}
                  />
                </div>

                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={submitContactMutation.isPending}
                >
                  {submitContactMutation.isPending
                    ? "Sending message..."
                    : "Send Inquiry"}
                </button>
              </form>
            </>
          ) : (
            <div className="state-panel">
              <p style={{ marginTop: 0, marginBottom: "0.75rem" }}>
                Online inquiry submissions are currently paused. Please reach us
                directly via email or WhatsApp.
              </p>
              {supportEmail ? (
                <a href={`mailto:${supportEmail}`} className="btn btn-outline btn-sm">
                  Email {supportEmail}
                </a>
              ) : null}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
