import json
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)  # Reproducible dataset every time you run it

BASE_DIR = Path("data")
KB_DIR = BASE_DIR / "kb_sources"
BASE_DIR.mkdir(parents=True, exist_ok=True)
KB_DIR.mkdir(parents=True, exist_ok=True)

SCENARIOS = [
    {
        "category": "Network",
        "assignment_group": "Network Operations",
        "titles": [
            "VPN Gateway Timeout in EU-West",
            "Cisco AnyConnect Error 789 on Remote Client",
            "Branch Office SD-WAN Packet Loss Spike",
            "Corporate DNS Resolution Delay for Internal Domains",
        ],
        "descriptions": [
            "Users in EU-West receive Error 789 when connecting to corporate Cisco AnyConnect VPN.",
            "Remote employees report intermittent tunnel drops and slow authentication over VPN.",
            "Packet loss reached 6% on primary MPLS/SD-WAN link between HQ and regional branch.",
            "Internal service hostnames intermittently time out during DNS lookup.",
        ],
        "resolutions": [
            "Verified split-tunnel routing table on gateway gw-eu-02 and cleared stale sessions.",
            "Advised users to flush DNS cache, test mobile hotspot vs ISP UDP 500/4500, and re-import VPN profile.",
            "Failed over traffic to secondary circuit and opened carrier ticket for link stabilization.",
            "Restarted caching resolver service and updated forwarder health check thresholds.",
        ],
    },
    {
        "category": "Data Platform",
        "assignment_group": "Data Engineering",
        "titles": [
            "Snowflake ETL Warehouse Query Queuing",
            "Airflow DAG Task Timeout on Ingestion Pipeline",
            "Databricks Job Cluster Startup Failure",
            "dbt Incremental Model Row Count Mismatch",
        ],
        "descriptions": [
            "Scheduled BI and ETL queries queued for over 10 minutes on WH_ANALYTICS_M.",
            "Nightly ingestion DAG failed after exceeding 45-minute execution SLA.",
            "Spark worker nodes failed to provision due to cloud spot instance capacity.",
            "Daily incremental load produced duplicate keys after upstream schema change.",
        ],
        "resolutions": [
            "Enabled multi-cluster auto-scaling (1 to 3 clusters, Economy policy) and tuned STATEMENT_QUEUED_TIMEOUT_IN_SECONDS.",
            "Optimized SQL join predicate pushdown and partitioned source extract by event_date.",
            "Switched worker pool fallback to on-demand instances for critical production jobs.",
            "Applied deduplication merge key fix and backfilled affected partition.",
        ],
    },
    {
        "category": "Identity & Access",
        "assignment_group": "Workplace IT",
        "titles": [
            "Outlook Desktop Authentication Loop",
            "SSO Login Prompt Repeated After Password Reset",
            "New Joiner Missing SaaS Group Permissions",
            "MFA Push Notification Delayed on Mobile App",
        ],
        "descriptions": [
            "Outlook repeatedly prompts for MFA token after recent password reset.",
            "User session stuck in sign-in loop across Microsoft 365 web and desktop apps.",
            "Newly onboarded employee lacks access to shared drive and ticketing project.",
            "Authenticator push notifications arrive several minutes late for select accounts.",
        ],
        "resolutions": [
            "Cleared stale ADAL/MicrosoftOffice16 entries in Credential Manager and reset AAD Broker cache.",
            "Revoked active refresh tokens in identity provider and forced clean re-authentication.",
            "Synchronized HR feed attribute and assigned standard role-based access bundle.",
            "Re-registered authenticator device and verified device clock sync.",
        ],
    },
    {
        "category": "Application",
        "assignment_group": "Core SRE",
        "titles": [
            "Production Payment API 503 Spike",
            "Checkout Service High Latency at Peak Traffic",
            "Webhook Delivery Backlog in Notification Worker",
            "Report Export Job Stuck in Queued State",
        ],
        "descriptions": [
            "503 Service Unavailable rate exceeded 4% on /api/v2/checkout.",
            "p95 response latency rose above 2.8s during promotional traffic burst.",
            "Outbound webhook queue grew past 15,000 pending messages.",
            "Large CSV/PDF export requests remained queued without worker pickup.",
        ],
        "resolutions": [
            "Recovered database read-replica connection pool and scaled API replicas.",
            "Added Redis response caching for catalog lookup and tuned connection pool limits.",
            "Increased worker concurrency and added exponential backoff retry for 429 responses.",
            "Restarted stalled background export worker pod and cleared stuck lock key.",
        ],
    },
    {
        "category": "Finance Systems",
        "assignment_group": "ERP Support",
        "titles": [
            "SAP Concur Expense Report Export Failure",
            "Monthly Ledger Posting Validation Error",
            "Vendor Bank Account Update Approval Stuck",
            "Tax Code Mapping Missing on Invoice Batch",
        ],
        "descriptions": [
            "CSV export fails with character encoding error on special vendor names.",
            "Period-end journal batch rejected due to unbalanced cost center line.",
            "Vendor bank detail change remained pending workflow approval past SLA.",
            "Imported invoice batch failed tax determination for cross-state supply.",
        ],
        "resolutions": [
            "Enforced UTF-8 export encoding and sanitized invalid characters in master data.",
            "Corrected rounding adjustment line and re-submitted journal batch successfully.",
            "Routed stuck approval task to backup finance approver and completed audit check.",
            "Updated tax jurisdiction rule table and re-processed failed invoice lines.",
        ],
    },
]

PRIORITIES = ["P1 - Critical", "P2 - High", "P3 - Medium", "P4 - Low"]
STATUSES = ["Open", "In Progress", "Resolved", "Closed"]
USERS = [
    "arjun.mehta@company.com",
    "priya.sharma@company.com",
    "rohan.verma@company.com",
    "neha.kapoor@company.com",
    "vikram.nair@company.com",
    "ananya.iyer@company.com",
    "monitoring-alert@company.com",
]

def generate_100_incidents() -> list[dict]:
    incidents = []
    start_time = datetime(2026, 11, 1, 8, 0, 0)

    for i in range(100):
        inc_id = f"INC{1000 + i}"
        scenario = SCENARIOS[i % len(SCENARIOS)]
        idx = (i // len(SCENARIOS)) % len(scenario["titles"])

        # Make P1 critical incidents slightly less frequent than P2-P4
        priority = random.choices(PRIORITIES, weights=[0.10, 0.25, 0.40, 0.25], k=1)[0]
        status = random.choices(STATUSES, weights=[0.20, 0.30, 0.30, 0.20], k=1)[0]
        created_dt = start_time + timedelta(hours=i * 7, minutes=random.randint(0, 59))

        is_closed_or_resolved = status in {"Resolved", "Closed"}
        incidents.append({
            "incident_id": inc_id,
            "title": scenario["titles"][idx],
            "status": status,
            "priority": priority,
            "category": scenario["category"],
            "assignment_group": scenario["assignment_group"],
            "reported_by": random.choice(USERS),
            "created_at": created_dt.isoformat() + "Z",
            "description": scenario["descriptions"][idx],
            "resolution_notes": scenario["resolutions"][idx] if is_closed_or_resolved else "Investigation in progress per standard runbook.",
        })

    return incidents

CONFLUENCE_RUNBOOKS = [
    {
        "doc_id": "CONF-RB-01",
        "source_name": "Confluence - IT Runbooks",
        "title": "VPN Gateway Timeout & Cisco AnyConnect Error 789 Runbook",
        "category": "Network",
        "content": (
            "1. Ask the user to test switching from home/public Wi-Fi to a mobile hotspot to check if ISP blocks UDP ports 500/4500. "
            "2. Run 'ipconfig /flushdns' and clear stale network adapters on Windows. "
            "3. Re-import the latest VPN profile from the IT Self-Service Portal. "
            "4. If regional gateway timeouts affect multiple users, escalate to Network Operations to inspect split-tunnel routes."
        ),
    },
    {
        "doc_id": "CONF-RB-02",
        "source_name": "Confluence - IT Runbooks",
        "title": "Outlook & Microsoft 365 MFA Authentication Loop Runbook",
        "category": "Identity & Access",
        "content": (
            "1. Close Outlook and sign out of Office applications. "
            "2. Open Windows Credential Manager and remove cached 'MicrosoftOffice16' or 'ADAL' credentials. "
            "3. Clear '%localappdata%\\Packages\\Microsoft.AAD.BrokerPlugin_cw5n1h2txyewy' if prompts persist. "
            "4. If the loop continues after a password reset, ask Identity Admin to revoke active refresh tokens."
        ),
    },
    {
        "doc_id": "CONF-RB-03",
        "source_name": "Confluence - IT Runbooks",
        "title": "Snowflake Virtual Warehouse Queuing & Concurrency Runbook",
        "category": "Data Platform",
        "content": (
            "1. Inspect QUERY_HISTORY for long-running table scans, spilled partitions, or blocked locks. "
            "2. Configure multi-cluster auto-scaling (Min: 1, Max: 3, Policy: Economy) for concurrent BI/Airflow workloads. "
            "3. Set STATEMENT_QUEUED_TIMEOUT_IN_SECONDS so runaway jobs fail fast instead of stalling queues."
        ),
    },
    {
        "doc_id": "CONF-RB-04",
        "source_name": "Confluence - IT Runbooks",
        "title": "Production API 503 Spike & High Latency Triage Runbook",
        "category": "Application",
        "content": (
            "1. Check database connection pool saturation, read-replica lag, and upstream dependency 5xx rates. "
            "2. Verify Kubernetes/container pod restarts and CPU/memory throttling. "
            "3. Scale service replicas or fail over unhealthy read-replicas while keeping Core SRE incident bridge active."
        ),
    },
]

SHAREPOINT_POLICIES = [
    {
        "doc_id": "SP-POL-01",
        "source_name": "SharePoint - Governance & SLAs",
        "title": "Incident Priority Matrix (P1 to P4) and Response SLAs",
        "category": "ITSM Policy",
        "content": (
            "P1 - Critical: Production outage or security incident impacting core operations or >25% users; 15-minute response SLA. "
            "P2 - High: Major degradation of a key service (such as regional VPN or ETL pipeline) with limited workaround; 1-hour response SLA. "
            "P3 - Medium: Single-user or non-critical issue with an available workaround; 4-hour response SLA. "
            "P4 - Low: Minor defect, export formatting issue, or informational request; 24-hour response SLA."
        ),
    },
    {
        "doc_id": "SP-POL-02",
        "source_name": "SharePoint - Governance & SLAs",
        "title": "Role-Based Access Control (RBAC) & Joiner Access Policy",
        "category": "Identity & Access",
        "content": (
            "All application, warehouse, and ERP permissions must follow least-privilege RBAC tied to job role and department. "
            "Standard joiner access is provisioned automatically from the HR feed; elevated or production write access requires manager and data/system owner approval."
        ),
    },
    {
        "doc_id": "SP-POL-03",
        "source_name": "SharePoint - Governance & SLAs",
        "title": "Finance & ERP Data Change Control Policy",
        "category": "Finance Systems",
        "content": (
            "Changes to vendor banking records, tax mappings, or posted ledger entries require dual sign-off and UTF-8 audit-safe exports. "
            "Emergency fixes during close periods must be logged in ITSM with a post-change verification note."
        ),
    },
]

KNOWN_ERRORS_DB = [
    {
        "doc_id": "KE-2026-104",
        "source_name": "ServiceNow - Known Error DB",
        "title": "KE-2026-104: Stale Broker Cache Causes Post-Reset MFA Loop",
        "category": "Identity & Access",
        "workaround": "Clear AAD BrokerPlugin folder and re-authenticate in browser before opening Outlook.",
        "permanent_fix": "Deploy updated Microsoft 365 desktop build and enforce token refresh policy.",
        "content": (
            "Known Error KE-2026-104 affects users whose password was rotated within the last 24 hours. "
            "Workaround: Clear AAD BrokerPlugin folder and re-authenticate in browser before opening Outlook. "
            "Permanent fix: Deploy updated Microsoft 365 desktop build and enforce token refresh policy."
        ),
    },
    {
        "doc_id": "KE-2026-118",
        "source_name": "ServiceNow - Known Error DB",
        "title": "KE-2026-118: Non-UTF8 Vendor Names Break Finance CSV Export",
        "category": "Finance Systems",
        "workaround": "Sanitize non-UTF8 characters in the vendor record and export with UTF-8 encoding.",
        "permanent_fix": "Add input validation on vendor master import pipeline to strip control/non-UTF8 characters.",
        "content": (
            "Known Error KE-2026-118 triggers encoding errors during expense or vendor CSV exports. "
            "Workaround: Sanitize non-UTF8 characters in the vendor record and export with UTF-8 encoding. "
            "Permanent fix: Add input validation on vendor master import pipeline to strip control/non-UTF8 characters."
        ),
    },
]

def main():
    incidents = generate_100_incidents()
    with open(BASE_DIR / "incidents.json", "w", encoding="utf-8") as f:
        json.dump(incidents, f, indent=2)

    with open(KB_DIR / "confluence_runbooks.json", "w", encoding="utf-8") as f:
        json.dump(CONFLUENCE_RUNBOOKS, f, indent=2)

    with open(KB_DIR / "sharepoint_policies.json", "w", encoding="utf-8") as f:
        json.dump(SHAREPOINT_POLICIES, f, indent=2)

    with open(KB_DIR / "known_errors_db.json", "w", encoding="utf-8") as f:
        json.dump(KNOWN_ERRORS_DB, f, indent=2)

    print(f"Generated {len(incidents)} incidents in data/incidents.json")
    print(
        f"Generated KB sources in data/kb_sources/: "
        f"{len(CONFLUENCE_RUNBOOKS)} runbooks, "
        f"{len(SHAREPOINT_POLICIES)} policies, "
        f"{len(KNOWN_ERRORS_DB)} known errors."
    )

if __name__ == "__main__":
    main()