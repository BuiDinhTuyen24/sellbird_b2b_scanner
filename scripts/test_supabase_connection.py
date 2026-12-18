"""CLI utility to test real Supabase connectivity and schema alignment (Task D05).

Usage:
    python scripts/test_supabase_connection.py
    python scripts/test_supabase_connection.py --smoke-test
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.contracts import CompanyTarget, DomainRunResult, RunSummary  # noqa: E402
from app.persistence import SupabasePersistenceError, SupabaseRepository  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify real Supabase connection and 5-table schema.")
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Also test idempotent upsert/read on companies, scan_runs, and scan_run_companies (and clean up).",
    )
    args = parser.parse_args(argv)

    try:
        with SupabaseRepository() as repo:
            tables = repo.health_check()
            result: dict[str, object] = {"connected": True, "tables": tables}

            if args.smoke_test:
                test_company = CompanyTarget(
                    company_id="cmp_smoke_test_0001",
                    company_name="Sellbird Smoke Test Co",
                    normalized_domain="smoke-test-sellbird.invalid",
                    official_url="https://smoke-test-sellbird.invalid",
                    verification_status="unverified",
                )
                repo.upsert_company(test_company)
                fetched = repo.get_company_by_domain("smoke-test-sellbird.invalid")
                assert fetched is not None and fetched["company_id"] == test_company.company_id

                run_summary = RunSummary(
                    scan_run_id="run_smoke_test_0001",
                    status="completed",
                    processing_key="smoke_key",
                    companies_attempted=1,
                    companies_succeeded=1,
                )
                repo.upsert_scan_run(run_summary, trigger_type="manual")
                repo.mark_company_status(
                    run_summary.scan_run_id,
                    DomainRunResult(
                        company_id=test_company.company_id,
                        normalized_domain=test_company.normalized_domain,
                        status="completed",
                        processing_key="smoke_key",
                    ),
                )
                status = repo.get_company_status(run_summary.scan_run_id, test_company.company_id)
                assert status is not None and status.status == "completed"

                # Clean up smoke test rows
                repo._request("DELETE", "scan_runs", params={"scan_run_id": f"eq.{run_summary.scan_run_id}"})
                repo._request("DELETE", "companies", params={"company_id": f"eq.{test_company.company_id}"})
                result["smoke_test"] = "passed_and_cleaned_up"

            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
    except SupabasePersistenceError as exc:
        print(json.dumps({"connected": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
