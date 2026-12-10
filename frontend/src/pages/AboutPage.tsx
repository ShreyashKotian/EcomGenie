import { Link } from "react-router";
import { useSiteConfig } from "../hooks/useSiteConfig";
import { sanitizePlainTextParagraphs } from "../lib/sanitize";

export function AboutPage() {
  const { config } = useSiteConfig();
  const brandName = config.brand_name.trim() || "SK";

  const storyParagraphs = sanitizePlainTextParagraphs(config.about_story);
  const aboutValues = (config.about_values ?? []).filter(
    (item) => item.title.trim() || item.description.trim()
  );
  const whyChooseUs = (config.why_choose_us ?? []).filter(
    (item) => item.title.trim() || item.description.trim()
  );
  const achievements = (config.achievements ?? []).filter(
    (item) => item.label.trim() && item.value.trim()
  );

  const hasEstablishedYear =
    typeof config.established_year === "number" &&
    Number.isFinite(config.established_year) &&
    config.established_year > 0;

  const hasFounder = Boolean(
    config.founder_name.trim() || config.founder_quote.trim()
  );

  return (
    <div className="container">
      <section className="about-hero" aria-labelledby="about-heading">
        <div className="about-eyebrow-row">
          <span className="hero-eyebrow">About {brandName}</span>
          {hasEstablishedYear ? (
            <span className="badge badge-neutral">
              Established {config.established_year}
            </span>
          ) : null}
        </div>
        <h1 id="about-heading" className="hero-title">
          {config.about_headline}
        </h1>
        {config.about_intro.trim() ? (
          <p className="hero-subtitle" style={{ maxWidth: "68ch" }}>
            {config.about_intro}
          </p>
        ) : null}
        <div className="hero-actions">
          <Link to="/shop" className="btn btn-primary">
            Explore Catalog
          </Link>
          <Link to="/contact" className="btn btn-outline">
            Contact Us
          </Link>
        </div>
      </section>

      {storyParagraphs.length > 0 ? (
        <section className="section-block surface-card" aria-labelledby="story-heading">
          <h2 id="story-heading" className="section-title" style={{ marginBottom: "0.875rem" }}>
            Our Story
          </h2>
          <div className="policy-body">
            {storyParagraphs.map((paragraph, index) => (
              <p key={index}>{paragraph}</p>
            ))}
          </div>
        </section>
      ) : null}

      {config.about_mission.trim() || config.about_vision.trim() ? (
        <section className="section-block" aria-label="Mission and Vision">
          <div className="about-grid-two">
            {config.about_mission.trim() ? (
              <article className="surface-card">
                <h2 className="section-title" style={{ fontSize: "1.25rem", marginBottom: "0.625rem" }}>
                  Our Mission
                </h2>
                <p style={{ margin: 0, color: "var(--text-secondary)" }}>
                  {config.about_mission}
                </p>
              </article>
            ) : null}
            {config.about_vision.trim() ? (
              <article className="surface-card">
                <h2 className="section-title" style={{ fontSize: "1.25rem", marginBottom: "0.625rem" }}>
                  Our Vision
                </h2>
                <p style={{ margin: 0, color: "var(--text-secondary)" }}>
                  {config.about_vision}
                </p>
              </article>
            ) : null}
          </div>
        </section>
      ) : null}

      {aboutValues.length > 0 ? (
        <section className="section-block" aria-labelledby="values-heading">
          <div className="section-header">
            <h2 id="values-heading" className="section-title">
              Core Values
            </h2>
          </div>
          <div className="about-cards-grid">
            {aboutValues.map((item, idx) => (
              <article key={`${item.title}-${idx}`} className="about-value-card">
                {item.title.trim() ? <h3>{item.title}</h3> : null}
                {item.description.trim() ? <p>{item.description}</p> : null}
              </article>
            ))}
          </div>
        </section>
      ) : null}

      {whyChooseUs.length > 0 ? (
        <section className="section-block" aria-labelledby="why-heading">
          <div className="section-header">
            <h2 id="why-heading" className="section-title">
              Why Choose {brandName}
            </h2>
          </div>
          <div className="about-cards-grid">
            {whyChooseUs.map((item, idx) => (
              <article key={`${item.title}-${idx}`} className="about-value-card">
                {item.title.trim() ? <h3>{item.title}</h3> : null}
                {item.description.trim() ? <p>{item.description}</p> : null}
              </article>
            ))}
          </div>
        </section>
      ) : null}

      {hasFounder ? (
        <section className="section-block" aria-labelledby="founder-heading">
          <div className="surface-card about-founder-card">
            <h2 id="founder-heading" className="section-title" style={{ fontSize: "1.25rem", marginBottom: "0.75rem" }}>
              Leadership &amp; Founder Note
            </h2>
            {config.founder_quote.trim() ? (
              <blockquote className="about-quote">
                &ldquo;{config.founder_quote.trim()}&rdquo;
              </blockquote>
            ) : null}
            {config.founder_name.trim() ? (
              <p className="about-founder-meta">
                <strong>{config.founder_name.trim()}</strong>
                {config.founder_role.trim() ? (
                  <span> &mdash; {config.founder_role.trim()}</span>
                ) : null}
              </p>
            ) : null}
          </div>
        </section>
      ) : null}

      {achievements.length > 0 ? (
        <section className="section-block" aria-labelledby="achievements-heading">
          <div className="section-header">
            <h2 id="achievements-heading" className="section-title">
              Milestones &amp; Highlights
            </h2>
          </div>
          <div className="achievements-grid">
            {achievements.map((item, idx) => (
              <div key={`${item.label}-${idx}`} className="achievement-card">
                <span className="achievement-value">{item.value}</span>
                <span className="achievement-label">{item.label}</span>
              </div>
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}
