from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.core.models import StoreSettings


class Command(BaseCommand):
    help = (
        "Applies a JSON file of non-sensitive business customization fields to the "
        "StoreSettings singleton (or exports current settings with --export)."
    )

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--file",
            type=str,
            help="Path to a UTF-8 JSON file containing StoreSettings fields to update.",
        )
        parser.add_argument(
            "--export",
            type=str,
            help="Export the current StoreSettings singleton to the specified JSON path.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Validate the JSON payload against StoreSettings.full_clean() without saving to DB.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        export_path = options.get("export")
        input_path = options.get("file")
        dry_run = bool(options.get("dry_run"))

        solo = StoreSettings.get_solo()
        editable_fields = {
            f.name
            for f in StoreSettings._meta.concrete_fields
            if f.editable and f.name not in {"id", "singleton_key", "updated_at"}
        }

        if export_path:
            target = Path(export_path).resolve()
            target.parent.mkdir(parents=True, exist_ok=True)
            payload = {name: getattr(solo, name) for name in sorted(editable_fields)}
            target.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            self.stdout.write(
                self.style.SUCCESS(f"Exported StoreSettings to {target}")
            )
            return

        if not input_path:
            raise CommandError("Specify either --file <path.json> or --export <path.json>.")

        source = Path(input_path).resolve()
        if not source.is_file():
            raise CommandError(f"JSON file not found: {source}")

        try:
            raw_data = json.loads(source.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise CommandError(f"Invalid JSON in {source}: {exc}") from exc

        if not isinstance(raw_data, dict):
            raise CommandError("Top-level JSON value must be an object mapping StoreSettings fields.")

        # Support nested 'policies' convenience key matching SiteConfigDTO
        data = dict(raw_data)
        if isinstance(data.get("policies"), dict):
            policies = data.pop("policies")
            policy_map = {
                "privacy": "privacy_policy",
                "terms": "terms_and_conditions",
                "shipping": "shipping_policy",
                "refund": "refund_policy",
            }
            for short_key, model_field in policy_map.items():
                if short_key in policies and model_field not in data:
                    data[model_field] = policies[short_key]

        unknown_keys = sorted(set(data.keys()) - editable_fields)
        if unknown_keys:
            raise CommandError(
                f"Unknown or read-only StoreSettings field(s): {', '.join(unknown_keys)}"
            )

        for key, value in data.items():
            setattr(solo, key, value)

        try:
            solo.full_clean()
        except ValidationError as exc:
            raise CommandError(f"StoreSettings validation failed: {exc.message_dict}") from exc

        if dry_run:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Dry-run passed: {len(data)} StoreSettings field(s) validated cleanly without DB write."
                )
            )
            return

        solo.save()
        self.stdout.write(
            self.style.SUCCESS(
                f"Updated {len(data)} StoreSettings field(s) for brand '{solo.brand_name}'."
            )
        )
