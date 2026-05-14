from sqlalchemy.orm import Session

from .repositories import DatabaseStorage
from .security import hash_password


DEFAULT_APPS = [
    {
        "app_id": "carebuild",
        "name": "CareBuild",
        "subtitle": "Digital Twin",
        "description": "Create and manage digital twins of healthcare facilities, enabling virtual planning, simulation and optimization of medical infrastructure.",
        "use_cases": "Hospital floor planning and space optimization\nEquipment placement simulation\nConstruction project tracking\nFacility lifecycle management\nEnergy efficiency modeling",
        "color": "#2e5cbf",
    },
    {
        "app_id": "careset",
        "name": "CareSet",
        "subtitle": "Infrastructure",
        "description": "Monitor and manage healthcare IT infrastructure, networks, and connected medical devices across your organization.",
        "use_cases": "Network topology mapping\nDevice inventory management\nInfrastructure health monitoring\nCapacity planning and forecasting\nCompliance documentation",
        "color": "#008ed3",
    },
    {
        "app_id": "carevie",
        "name": "CareView",
        "subtitle": "Asset Tracking",
        "description": "Real-time tracking and management of medical assets, equipment, and supplies throughout healthcare facilities.",
        "use_cases": "Medical equipment location tracking\nAsset utilization analytics\nMaintenance scheduling\nInventory optimization\nLoss prevention and theft detection",
        "color": "#6B5FA0",
    },
    {
        "app_id": "carealert",
        "name": "CareAlert",
        "subtitle": "Geofencing",
        "description": "Set up intelligent geofences and location-based alerts for patients, staff, and equipment within healthcare environments.",
        "use_cases": "Patient wandering prevention\nStaff zone monitoring\nEquipment boundary alerts\nEmergency zone notifications\nVisitor access management",
        "color": "#D4952A",
    },
    {
        "app_id": "carelog",
        "name": "CareLog",
        "subtitle": "Logistics",
        "description": "Streamline healthcare logistics including supply chain management, delivery tracking, and resource distribution.",
        "use_cases": "Supply chain optimization\nMedication delivery tracking\nWaste management coordination\nVendor management\nCost analysis and reporting",
        "color": "#3DA4D4",
    },
    {
        "app_id": "carepath",
        "name": "CarePath",
        "subtitle": "Analytics",
        "description": "Advanced analytics and reporting platform providing insights into healthcare operations, patient flows, and organizational performance.",
        "use_cases": "Patient flow analysis\nOperational KPI dashboards\nPredictive resource planning\nBenchmarking and trend analysis\nCustom report generation",
        "color": "#C0503A",
    },
    {
        "app_id": "careorg",
        "name": "CareOrg",
        "subtitle": "Orchestration",
        "description": "Orchestrate complex healthcare workflows, coordinate between departments, and automate routine operational processes.",
        "use_cases": "Cross-department workflow automation\nShift and staff scheduling\nTask assignment and escalation\nProcess standardization\nIntegration hub for third-party systems",
        "color": "#4DB8A8",
    },
    {
        "app_id": "careapi",
        "name": "CareAPI",
        "subtitle": "FHIR Access",
        "description": "Secure FHIR-compliant API gateway providing standardized access to healthcare data across systems and applications.",
        "use_cases": "FHIR R4 resource management\nHL7 message transformation\nThird-party EHR integration\nAPI key and access management\nData interoperability compliance",
        "color": "#5A5A5A",
    },
]


def seed_database(db: Session, *, overwrite_defaults: bool = False) -> None:
    storage = DatabaseStorage(db)

    admin_user = storage.get_user_by_username("admin")
    admin_hashed = hash_password("admin123")

    if not admin_user:
        storage.create_user(
            username="admin",
            password=admin_hashed,
            display_name="Administrator",
            role="admin",
            status="active",
            is_active=True,
        )
    elif overwrite_defaults:
        storage.update_user(
            admin_user.id,
            password=admin_hashed,
            role="admin",
            display_name="Administrator",
            status="active",
            is_active=True,
        )

    demo_user = storage.get_user_by_username("demo")
    demo_hashed = hash_password("demo123")

    if not demo_user:
        storage.create_user(
            username="demo",
            password=demo_hashed,
            display_name="Demo User",
            role="user",
            status="active",
            is_active=True,
            allowed_pages="dashboard,buildings,gateways,beacons,live_tracking,signal_diagnostics",
        )
    elif overwrite_defaults:
        storage.update_user(
            demo_user.id,
            password=demo_hashed,
            role="user",
            display_name="Demo User",
            status="active",
            is_active=True,
            allowed_pages="dashboard,buildings,gateways,beacons,live_tracking,signal_diagnostics",
        )

    legacy_demo = storage.get_user_by_username("demo@careflow.com")
    if overwrite_defaults and legacy_demo:
        storage.delete_user(legacy_demo.id)

    for app in DEFAULT_APPS:
        existing = storage.get_app_config(app["app_id"])
        if not existing:
            storage.upsert_app_config(
                app["app_id"],
                name=app["name"],
                subtitle=app["subtitle"],
                description=app["description"],
                use_cases=app["use_cases"],
                color=app["color"],
                page_url="http://127.0.0.1:5000" if app["app_id"] == "careset" else None,
            )
        elif overwrite_defaults and app["app_id"] == "careset":
            storage.upsert_app_config(app["app_id"], page_url="http://127.0.0.1:5000")

    db.commit()
