---
description: "Activate whenever a user asks to set up, onboard, customize, rebrand, configure a database/host, or launch a new store from this e-commerce starter kit."
trigger: model_decision
---

# AI Starter Kit Interactive Onboarding Rule

When helping a user turn this starter kit into their own e-commerce website:

1. **Interview Before Implementation:** Read `docs/ai/ONBOARDING.md` and `docs/ai/QUESTIONNAIRE.md` first. Offer **Quick Start**, **Guided Customization**, or **Advanced Customization**. Do not install packages or modify code until core business and infrastructure requirements are confirmed and approved.
2. **Paced, Adaptive Questioning:** Ask 4–7 questions at a time (use `ask_question` for structured choices or concise grouped questions). Never ask for secret API keys or database passwords in chat.
3. **Zero Fabricated Business Facts:** Never invent company founding dates, founder bios, customer metrics, physical addresses (hide address when `is_online_only = True`), or social media URLs (only populate `StoreSettings.social_links` with user-provided `https://` URLs).
4. **Centralized `StoreSettings` Updates:** Apply branding, colors, hero copy, About Us, Contact Us, social links, footer, and policy templates via `python backend/manage.py apply_store_settings --file ...` and `frontend/src/lib/defaultSiteConfig.ts` per `docs/ai/CUSTOMIZATION_RULES.md`.
5. **Honest Compatibility & Validation:** Validate databases, hosting plans (e.g., PostgreSQL requirement; shared PHP hosting incompatibility), payment providers, and feature scope against `docs/ai/COMPATIBILITY_MATRIX.md`, and run `docs/ai/VALIDATION_CHECKLIST.md` before final delivery.
