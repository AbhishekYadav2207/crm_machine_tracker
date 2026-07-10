<!-- IMAGE: Hero Banner -->

# CRM Machine Availability Tracker (CRMAT)

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue?logo=python&logoColor=white&style=flat-square" alt="Python Version" />
  <img src="https://img.shields.io/badge/Flask-3.0.0-green?logo=flask&logoColor=white&style=flat-square" alt="Flask Version" />
  <img src="https://img.shields.io/badge/SQLAlchemy-2.0.19-red?logo=sqlite&logoColor=white&style=flat-square" alt="SQLAlchemy Version" />
  <img src="https://img.shields.io/badge/License-MIT-brightgreen?style=flat-square" alt="License" />
  <img src="https://img.shields.io/badge/Aesthetics-Glassmorphism-purple?style=flat-square" alt="Design Theme" />
</p>

A central digital tracking and analytics platform for Crop Residue Management (CRM) agricultural machinery under the Government of India CRM scheme. CRMAT bridges the gap between Custom Hiring Centers (CHCs) and farmers by tracking real-time machine availability, enabling public bookings, and feeding granular telemetry data to state-level government analytics systems.

### 🔗 Quick Links
* [Project Overview](#project-overview) • [System Architecture](#system-architecture) • [User Roles](#user-roles) • [Folder Structure](#folder-structure) • [Database Design](#database-design) • [API Overview](#api-overview) • [Installation](#installation)

---

# Table of Contents
1. [Project Overview](#project-overview)
2. [Key Features](#key-features)
3. [Screenshots](#screenshots)
4. [System Architecture](#system-architecture)
5. [User Roles](#user-roles)
6. [Application Workflow](#application-workflow)
7. [Module Architecture](#module-architecture)
8. [Folder Structure](#folder-structure)
9. [Database Design](#database-design)
10. [Business Logic](#business-logic)
11. [API Overview](#api-overview)
12. [Authentication Flow](#authentication-flow)
13. [Machine Lifecycle](#machine-lifecycle)
14. [Booking Lifecycle](#booking-lifecycle)
15. [Request Processing Pipeline](#request-processing-pipeline)
16. [Data Flow](#data-flow)
17. [Analytics Pipeline](#analytics-pipeline)
18. [Error Handling](#error-handling)
19. [Security](#security)
20. [Configuration](#configuration)
21. [Installation](#installation)
22. [Running the Project](#running-the-project)
23. [Testing](#testing)
24. [Future Improvements](#future-improvements)
25. [Contributing](#contributing)
26. [License](#license)
27. [Acknowledgements](#acknowledgements)

---

# Project Overview

The **CRM Machine Availability Tracker (CRMAT)** is built to address a major challenge in agricultural administration: **crop residue management and stubble burning prevention**. In high-intensity farming zones, stubble burning degrades soil fertility and creates critical air quality issues. The Government of India subsidizes Crop Residue Management (CRM) machinery (such as Super Seeders, Happy Seeders, Mulchers, Balers, and Rotavators) through local Custom Hiring Centers (CHCs). However, without a central digital coordination framework, farmers often struggle to locate available equipment, leading to suboptimal utilization of expensive machinery and continued stubble burning.

### 🚜 What Problem This Project Solves
* **Low Visibility**: Farmers cannot easily locate nearby CHCs or check if specific residue management implements are free or in maintenance.
* **Administrative Gaps**: CHC managers manually track usage hours, leaving government agricultural officers with lagged or inaccurate metrics regarding scheme performance.
* **Underutilization**: Implements remain idle in some blocks while neighboring districts suffer from machinery shortages.

### 👥 Who Uses It
* **Farmers / Public Users**: Access the public portal to locate local CHCs via search parameters (state, district, pincode), view real-time machine availability, and register booking requests.
* **CHC Administrators**: Manage machine inventories, process (approve/reject) farmer booking requests, log daily machine usage metrics (Aadhar numbers, crop types, acreage covered, runtime), and track equipment maintenance status.
* **Government Agricultural Officers**: Monitor high-level regional telemetry via the S.M.A.R.T Command Center dashboard, filtering utilization statistics by state and district to identify operational bottlenecks and measure policy efficacy.

---

# Key Features

| Feature | Category | Description |
| :--- | :--- | :--- |
| **Regional CHC Discovery** | Public Portal | High-performance search interface utilizing SQL `ilike` wildcard mapping to scan CHCs by name, village location, or pincode. |
| **Real-time Status Tracking** | Machine Management | Tracks machines across distinct operating states: `Idle`, `In Use`, and `Maintenance` to ensure accurate operational visibility. |
| **Self-Service Bookings** | Farmers Portal | Automated request system allowing farmers to book machines for specific date windows, which immediately triggers logging alerts for CHC admins. |
| **S.M.A.R.T Command Center** | Government Analytics | Glassmorphic, dark-mode real-time administrative console displaying aggregate KPIs (Total CHCs, Connected Machinery, Booking Counts, System Runtime Uptime). |
| **Interactive State Drills** | Government Analytics | Javascript-driven interactive regional explorer that pulls district-level statistics via REST APIs asynchronously. |
| **Granular Usage Recording** | CHC Administration | Captures farmer Aadhar IDs, crop types (Wheat, Paddy, Mustard), field areas (acres), and specific usage timestamps, feeding the analytics compiler. |
| **Automated Notifications** | Notifications | Core logging service simulating email triggers to farmers when booking requests are received, approved, or rejected. |
| **Hardened Session Security** | Security | Custom session-validation middleware that forces automatic logout on 60 minutes of inactivity and prevents vertical or horizontal privilege escalation. |

---

# Screenshots

<!-- IMAGE: Login Page -->

<!-- IMAGE: Dashboard -->

<!-- IMAGE: Booking Workflow -->

<!-- IMAGE: Machine Details -->

<!-- IMAGE: Government Dashboard -->

---

# System Architecture

CRMAT is designed around a multi-layered, decoupleable monolithic structure utilizing a Flask application container, an ORM-based relational database layer, and interactive client interfaces.

```mermaid
graph TD
    Client["Client / User Agent (Web Browser)"]
    
    subgraph Presentation_Layer [Presentation Layer (Frontend)]
        UI["Jinja2 Templates (HTML5, Vanilla CSS, JS)"]
        D2["S.M.A.R.T. Glassmorphic Dashboard"]
    end
    
    subgraph Web_Server [Web Server / Routing Layer]
        App["Flask Web App (app.py)"]
        MW["Security Middleware (before/after request hooks)"]
        Blueprints["Blueprints (Public, CHC, Admin, API)"]
    end
    
    subgraph Business_Logic [Logic & Control Layer]
        Auth["Authentication Service (Flask-Login)"]
        Dec["Role Decorators (chc_admin_required, govt_admin_required)"]
        Val["Validation & Aggregation Engine"]
    end
    
    subgraph Data_Layer [Data Access Layer]
        ORM["SQLAlchemy ORM Model Mapping"]
        DB[(SQLite / PostgreSQL Database)]
    end
    
    Client <--> UI
    UI <--> MW
    MW <--> Blueprints
    Blueprints <--> Auth
    Blueprints <--> Dec
    Blueprints <--> Val
    Val <--> ORM
    ORM <--> DB
```

### Architectural Layers Explained

1. **Presentation Layer (Frontend)**:
   * **Base Jinja2 Engine**: Implements the base responsive layout ([base.html](file:///C:/--Files--/Programming/GitHub/crm_machine_tracker/templates/base.html)) using semantic HTML5 structures and custom styling sheets ([style.css](file:///C:/--Files--/Programming/GitHub/crm_machine_tracker/static/css/style.css)).
   * **S.M.A.R.T Interface**: Dedicated dashboard ([dashboard_v2.html](file:///C:/--Files--/Programming/GitHub/crm_machine_tracker/templates/admin/dashboard_v2.html)) written using a customized dark-mode glassmorphic CSS sheet ([dashboard_v2.css](file:///C:/--Files--/Programming/GitHub/crm_machine_tracker/static/css/dashboard_v2.css)) and asynchronous fetch scripts ([dashboard_v2.js](file:///C:/--Files--/Programming/GitHub/crm_machine_tracker/static/js/dashboard_v2.js)).

2. **Web Server / Routing Layer (Flask)**:
   * **Central Dispatcher**: [app.py](file:///C:/--Files--/Programming/GitHub/crm_machine_tracker/app.py) initializes the core Flask object, registers all blueprints, and binds middleware event handlers to the application context.
   * **Route Blueprints**: Isolates endpoints logically into dedicated modules: public search routes, CHC admin routes, government reports, and REST API controllers.

3. **Logic & Control Layer**:
   * **Flask-Login Controller**: Manages cookie-based user session lifecycles, unauthorized handler redirects, and load user bindings ([auth.py](file:///C:/--Files--/Programming/GitHub/crm_machine_tracker/auth.py)).
   * **Role-Based Access Control (RBAC)**: Custom wrappers defined in [decorators.py](file:///C:/--Files--/Programming/GitHub/crm_machine_tracker/decorators.py) intercept incoming requests to verify current session roles against authorization contracts.

4. **Data Access Layer**:
   * **SQLAlchemy ORM Mapping**: Represents business entities as strongly-typed Python classes in [models.py](file:///C:/--Files--/Programming/GitHub/crm_machine_tracker/models.py).
   * **Physical Database System**: Uses SQLite for local prototyping/testing, easily scalable to PostgreSQL in production environments.

---

# User Roles

CRMAT implements a strict RBAC policy. The system defines three main user categories with the following privileges and constraints:

| Role | Interface | Capabilities | Restrictions |
| :--- | :--- | :--- | :--- |
| **Public User / Farmer** | Public Site (`/`) | • Search CHCs by name, state, district, and pincode.<br>• View details of available machines at a CHC.<br>• Submit booking requests for crop residue machines. | • Cannot log usage logs.<br>• Cannot modify machine entries.<br>• Cannot access analytics dashboards. |
| **CHC Administrator** | CHC Portal (`/chc`) | • Full access to CHC-scoped dashboard.<br>• Add/edit machines, and manually update status (`Idle`, `Maintenance`).<br>• Approve or reject incoming farmer booking requests.<br>• Perform machine handover and record runtime logs (with Aadhar numbers). | • Restricted to operations within their assigned CHC (`chc_id`).<br>• Cannot access regional or state-wide analytics dashboards.<br>• Cannot create other users. |
| **Government Admin** | Command Center (`/admin`) | • Access S.M.A.R.T analytics console (KPIs, status distributions).<br>• Query state-wise and district-wise performance tables.<br>• View all machines under maintenance across all CHCs. | • Completely read-only access to all database models.<br>• Cannot add, edit, or delete any machine, user, usage, or booking records. |

---

# Application Workflow

The path of a machine booking request from initiation to completion, data log archiving, and state-level KPI update:

```mermaid
flowchart TD
    Start([Farmer Visits Portal]) --> Search[Search CHC by Pincode/Location/Name]
    Search --> ViewInventory[View Available Machines]
    ViewInventory --> RequestBooking[Submit Booking Form]
    RequestBooking --> PendingState[Booking Created: Status Pending]
    PendingState --> EmailFarmer[Simulate Email: Booking Received]
    
    subgraph CHC_Admin_Actions [CHC Admin Portal]
        PendingState --> ReviewBooking{Review Booking}
        ReviewBooking -- Reject --> RejectBooking[Update Status: Rejected]
        RejectBooking --> EmailReject[Simulate Email: Booking Rejected]
        
        ReviewBooking -- Approve --> ApproveBooking[Update Status: Approved]
        ApproveBooking --> EmailApprove[Simulate Email: Booking Approved]
        
        ApproveBooking --> Handover[Farmer Pickup: Handover Machine]
        Handover --> ActiveBooking[Booking: Active, Machine: In Use]
        
        ActiveBooking --> RecordUsage[Log Usage Details & Return]
        RecordUsage --> CompleteBooking[Booking: Completed, Machine: Idle]
    end
    
    CompleteBooking --> CalculateStats[Calculate Cumulative Usage & Area Metrics]
    CalculateStats --> GovtAnalytics[Govt Admin: Monitor KPIs & Analytics]
    GovtAnalytics --> End([Workflow Completed])
```

### Workflow Steps Explained

1. **Discovery & Request**:
   * A farmer searches for local CHCs. The search engine executes wildcard queries on names or location fields.
   * The farmer selects a machine (e.g., *Super Seeder*) and inputs desired booking dates, name, email, and contact number.
   * A `Booking` record is instantiated in `Pending` state. The logging utility outputs an email simulation confirming receipt to the farmer.

2. **Administrative Approval**:
   * The CHC Admin inspects the booking requests view.
   * **Approve**: Booking status shifts to `Approved`. The system sends an email simulation providing the CHC admin's contact info.
   * **Reject**: Booking status shifts to `Rejected`. An email notification details the rejection.

3. **Handover & Operation**:
   * Upon farmer arrival, the CHC admin performs a **Handover**, shifting the booking status to `Active` and the machine status to `In Use`. The machine's `last_used_date` is updated.

4. **Return & Usage Log**:
   * Once the operation is complete, the farmer returns the machine.
   * The CHC Admin submits a **Record Usage** form capturing exact date/times, runtime, crop type, and crop residue details.
   * The machine status is reset to `Idle`, booking status changes to `Completed`, and cumulative usage aggregates are compiled immediately.

---

# Module Architecture

The modular communications map showing dependency flows and import chains across the codebase:

```mermaid
graph TD
    App([app.py]) --> Config[config.py]
    App --> Security[security.py]
    App --> Auth[auth.py]
    App --> Models[models.py]
    
    App --> PublicBP[routes/public.py]
    App --> CHCBP[routes/chc.py]
    App --> AdminBP[routes/admin.py]
    App --> APIBP[routes/api.py]
    
    CHCBP --> Dec[decorators.py]
    AdminBP --> Dec
    APIBP --> Dec
    
    PublicBP --> Utils[utils.py]
    CHCBP --> Utils
    
    PublicBP --> Models
    CHCBP --> Models
    AdminBP --> Models
    APIBP --> Models
```

### Communication Pipelines
* **Bootstrap Hook**: `app.py` acts as the root composer, utilizing `config.py` definitions and feeding the database instance into all blueprints via Flask application context.
* **Control Flows**: `routes/` modules import model classes from `models.py` directly, processing updates via SQLAlchemy database session context.
* **AOP Security Interceptors**: Route blueprints utilize wrappers from `decorators.py` to enforce role checking before executing controller logic.
* **Global Utilities**: Modules share utility helpers like logging simulation (`utils.py`) or session validation functions (`security.py`).

---

# Folder Structure

<!-- IMAGE: Folder Structure -->

```directory
crm_machine_tracker/
├── app.py                     # Main application entry point & configuration hooks
├── auth.py                    # Flask-Login initialization & session handlers
├── config.py                  # Environment-specific configuration setup
├── decorators.py              # Custom route access decorators (RBAC checks)
├── models.py                  # SQLAlchemy ORM Database Schemas & Relations
├── requirements.txt           # Python package dependency manifest
├── security.py                # Security headers middleware & session timeout logic
├── seed_data.py               # Database flushing, population, and JSON export script
├── seeded_data_reference.json # JSON database export reference for developers
├── utils.py                   # Global system helper functions (Email Simulator)
├── instance/                  # Flask instance directory (contains SQLite database)
│   └── database.db            # Default development SQLite file
├── routes/                    # Application route controllers (Blueprints)
│   ├── admin.py               # Government administrative reporting & analytics
│   ├── api.py                 # REST JSON endpoints for dashboard async loads
│   ├── chc.py                 # CHC inventories, bookings approvals, usage logs
│   └── public.py              # Farmer searches, lists, and booking request views
├── static/                    # Browser assets directory
│   ├── css/
│   │   ├── dashboard_v2.css   # Dark-theme styles for government dashboard
│   │   └── style.css          # Main stylesheet for public/CHC admin portals
│   └── js/
│       └── dashboard_v2.js    # Fetch clients & DOM animation scripts for Govt analytics
└── templates/                 # Jinja2 HTML layout templates
    ├── base.html              # Core container layout & navbar
    ├── admin/                 # Government view templates (v2 Dash, Analytics)
    ├── auth/                  # Authentication views (Login screen)
    ├── chc/                   # CHC inventories, handovers, usage logging templates
    └── public/                # Public search, directories, and booking forms
```

---

# Database Design

CRMAT uses a relational database schema structured to store hierarchical entities (CHCs -> Users, Machines, Bookings, Usages) and support performant analytical query execution.

```mermaid
erDiagram
    CHC ||--o{ MACHINE : hosts
    CHC ||--o{ USER : employs
    CHC ||--o{ BOOKING : receives
    MACHINE ||--o{ BOOKING : reserved_by
    MACHINE ||--o{ MACHINE_USAGE : logs
    USER ||--o{ BOOKING : approves
    BOOKING ||--o{ MACHINE_USAGE : tracks
    
    CHC {
        int chc_id PK "Primary Key"
        string chc_name "Nullable=False"
        string state "Nullable=True"
        string district "Nullable=True"
        string location "Nullable=False"
        string pincode "Nullable=False"
        string admin_name "Nullable=False"
        string contact_number "Nullable=False"
        string email "Nullable=False"
        int total_machines "Default=0"
    }
    MACHINE {
        int machine_id PK "Primary Key"
        string machine_code UK "Unique, Nullable=False"
        string machine_name "Nullable=False"
        string machine_type "Nullable=False"
        int purchase_year "Nullable=False"
        string status "Default='Idle'"
        int chc_id FK "Foreign Key -> CHC"
        numeric total_hours_used "Default=0.00"
        numeric total_hours_this_month "Default=0.00"
        numeric avg_monthly_usage "Default=0.00"
        int usage_frequency_per_month "Default=0"
        date last_used_date "Nullable=True"
        date last_serviced_date "Nullable=True"
    }
    USER {
        int user_id PK "Primary Key"
        string full_name "Nullable=False"
        string username UK "Unique, Nullable=False"
        string password_hash "Nullable=False"
        string role "Nullable=False"
        int chc_id FK "Foreign Key -> CHC (Nullable=True)"
        string email "Nullable=True"
        string phone_no "Nullable=True"
        string designation "Nullable=True"
        datetime last_login "Nullable=True"
    }
    BOOKING {
        int booking_id PK "Primary Key"
        int chc_id FK "Foreign Key -> CHC"
        int machine_id FK "Foreign Key -> Machine"
        date booking_date "Default=utcnow"
        date start_date "Nullable=False"
        date end_date "Nullable=False"
        string booking_status "Default='Pending'"
        int approved_by FK "Foreign Key -> User (Nullable=True)"
        string farmer_name "Nullable=True"
        string farmer_contact "Nullable=True"
        string farmer_email "Nullable=True"
        datetime created_at "Default=utcnow"
    }
    MACHINE_USAGE {
        int usage_id PK "Primary Key"
        int machine_id FK "Foreign Key -> Machine"
        int chc_id FK "Foreign Key -> CHC"
        int booking_id FK "Foreign Key -> Booking (Nullable=True)"
        string farmer_name "Nullable=False"
        string farmer_contact "Nullable=False"
        string farmer_aadhar_no "Nullable=True"
        date usage_date "Nullable=False"
        time start_time "Nullable=False"
        time end_time "Nullable=False"
        numeric total_usage_hours "Nullable=False"
        string purpose "Nullable=True"
        string crop_type "Nullable=True"
        numeric field_area_covered "Nullable=True"
        string remarks "Nullable=True"
        datetime created_at "Default=utcnow"
    }
```

### Models & Schema Mapping

#### 1. CHC Entity (`chc` Table)
* Represents a physical Custom Hiring Center.
* **Relationships**:
  * One-to-many relationship with `Machine` models (backref `chc`, lazy evaluation).
  * One-to-many relationship with `User` models (backref `chc`, lazy evaluation).
  * One-to-many relationship with `Booking` models (backref `chc`, lazy evaluation).

#### 2. Machine Entity (`machine` Table)
* Represents agricultural machinery implements (Super Seeders, Happy Seeders, etc.) registered under a CHC.
* **Relationships**:
  * Belongs to a single `CHC` via foreign key `chc_id` constraint.
  * One-to-many relationship with `Booking` models (backref `machine`).
  * One-to-many relationship with `MachineUsage` models (backref `machine`).

#### 3. User Entity (`users` Table)
* Enforces Flask-Login identity integration (`UserMixin`). Stores administrative credentials.
* **Relationships**:
  * Optionally links to a `CHC` via foreign key `chc_id` (null represents government administrators).

#### 4. Booking Entity (`booking` Table)
* Tracks reservation periods of specific machines requested by farmers or created directly by CHC admins.
* **Relationships**:
  * References a `CHC` (`chc_id`), a `Machine` (`machine_id`), and an approving `User` (`approved_by`).
  * One-to-many relationship with `MachineUsage` models (backref `booking`).

#### 5. MachineUsage Entity (`machine_usage` Table)
* Tracks the actual logged parameters of machinery work. Contains cumulative hours, crop categories, and farmer Aadhar numbers.
* **Relationships**:
  * References `Machine` (`machine_id`), `CHC` (`chc_id`), and optionally links to a `Booking` (`booking_id`).

---

# Business Logic

CRMAT contains specific validation checks and transactional processes:

### 1. Booking State Decisions & Email Simulation
When a booking request is received from a public farmer:
1. **Validation**: Check date formats. If invalid, the submission is rejected.
2. **Transaction**: Save booking under `Pending` status.
3. **Simulated Trigger**: Output an email confirmation to log buffers:
```python
send_email(
    to_email=farmer_email,
    subject=f"Booking Request Received - {machine.machine_name}",
    body=f"Dear {farmer_name}..."
)
```
Upon CHC approval, the booking shifts to `Approved` status, recording the administrator's UID under `approved_by`. Rejection changes the status to `Rejected`.

### 2. Handover Transaction
1. **Condition**: Booking must be in `Approved` status.
2. **Execution**:
   * Set booking status to `Active`.
   * Update the target machine's status to `In Use`.
   * Update the machine's `last_used_date` to the current system date.

### 3. Usage Aggregations & Release Pipeline
The transition from `Active` to `Completed` calculates cumulative usage statistics:
1. **Inputs**: Capture `total_usage_hours`, `field_area_covered`, and crop metadata.
2. **Accumulation**:
   * Add the logged hours to `Machine.total_hours_used`.
   * Add the logged hours to `Machine.total_hours_this_month`.
   * Increment `Machine.usage_frequency_per_month` by 1.
   * Update `Machine.last_used_date` to the usage date.
3. **Release**: Set the machine status back to `Idle` and the booking status to `Completed`.

---

# API Overview

The `api_bp` blueprint provides JSON endpoints for client-side scripts.

| Method | Endpoint | Description | Authentication | Request Parameters | Response Sample | Status Codes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **GET** | `/api/stats/summary` | Returns high-level metrics for KPIs. | Required (`GOVT_ADMIN`) | None | `{"active_machines": 10, "total_bookings": 45, "total_hours": 320.5}` | `200`, `500` |
| **GET** | `/api/state/<state_name>/districts` | Returns district statistics. | Required (`GOVT_ADMIN`) | `state_name` (in URI path) | `[{"hours": 120.4, "machines": 5, "name": "Karnal"}]` | `200`, `500` |
| **GET** | `/api/chc/<chc_id>/machines` | Returns machines for a CHC. | Required | `chc_id` (in URI path) | `[{"code": "HR-KA-12", "id": 1, "status": "Idle", "total_hours": 45.5}]` | `200`, `403` |
| **GET** | `/api/machine/<machine_id>/details` | Returns usage stats and history logs. | Required | `machine_id` (in URI path) | `{"history": [{"date": "2026-07-01", "hours": 4.5}], "name": "Mulcher 1"}` | `200`, `403`, `404` |

*Note: For `/api/chc/<chc_id>/machines` and `/api/machine/<machine_id>/details`, CHC Admins are restricted to resources belonging to their own assigned `chc_id` (returns `403 Unauthorized` on validation failures).*

---

# Authentication Flow

CRMAT uses session-based authentication with Werkzeug password hashing.

```mermaid
sequenceDiagram
    autonumber
    actor User as User Browser
    participant App as app.py
    participant Auth as auth.py (LoginManager)
    participant DB as SQLite DB
    
    User->>App: POST /login (username, password, remember)
    App->>DB: Query User by username
    DB-->>App: Return User Record (with password_hash)
    App->>App: check_password_hash(password_hash, password)
    alt Hash Matches
        App->>Auth: login_user(user, remember)
        Auth-->>App: Cookie Session Set
        App->>DB: Update User.last_login = datetime.utcnow()
        DB-->>App: Commit transaction
        App-->>User: Redirect to dashboard (Role-based)
    else Hash Fails
        App-->>User: Render login.html with Flash Warning
    end
```

---

# Machine Lifecycle

The state transition flow for tracked machinery:

```mermaid
stateDiagram-v2
    [*] --> Idle: Machine Created (Initial Status)
    Idle --> InUse: Handover recorded (Active Booking)
    InUse --> Idle: Usage recorded & released (Completed Booking)
    Idle --> Maintenance: Manually flag for service
    Maintenance --> Idle: Manually mark as serviced
    InUse --> Maintenance: Urgent breakdown reported (manual transition)
```

---

# Booking Lifecycle

The state transitions of a crop residue management machinery reservation:

```mermaid
stateDiagram-v2
    [*] --> Pending: Submitted by Public Farmer
    Pending --> Approved: Approved by CHC Admin
    Pending --> Rejected: Rejected by CHC Admin
    
    [*] --> Approved: Created directly by CHC Admin
    
    Approved --> Active: Machine Handed Over to Farmer
    Active --> Completed: Usage Logged & Machine Returned
    
    Rejected --> [*]
    Completed --> [*]
```

---

# Request Processing Pipeline

The sequence of interceptors and handlers for incoming HTTP requests:

```mermaid
sequenceDiagram
    autonumber
    actor Client as Client Browser
    participant App as app.py (Middleware)
    participant Sec as security.py
    participant Route as routes/ (Blueprints)
    participant DB as SQLite Database
    
    Client->>App: Send HTTP Request (e.g. GET /chc/dashboard)
    App->>Sec: check_session_timeout()
    alt Session Expired
        Sec-->>App: Session status (False)
        App-->>Client: Redirect to /login (302)
    else Session Valid
        Sec-->>App: Session status (True)
        App->>Route: Match endpoint and invoke views
        Route->>Route: Check custom decorators (e.g., chc_admin_required)
        alt Unauthorized User
            Route-->>Client: Redirect to / (Access Denied)
        else Authorized User
            Route->>DB: Query DB via SQLALchemy
            DB-->>Route: Return SQLAlchemy Object
            Route->>App: Render Jinja2 Template Response
            App->>Sec: add_security_headers(response)
            Sec-->>App: Response with HTTP Headers (CSP, Frame, HSTS, No-Cache)
            App-->>Client: Return HTTP Response (200 OK)
        end
    end
```

---

# Data Flow

The flow of data from user input interfaces through validation to storage and output response:

```mermaid
flowchart LR
    UI[Client Form / UI Interface] -->|HTTP Request| API[Flask Blueprint Controller]
    API -->|Validation & Form Cleaning| Logic[Business Logic & Decorators]
    Logic -->|SQLAlchemy Operations| ORM[ORM Data Mapper]
    ORM -->|Transactional Commit| DB[(SQLite Database)]
    DB -->|ORM Models| ORM
    ORM -->|Context Data| API
    API -->|Rendered HTML / JSON Response| UI
```

---

# Analytics Pipeline

CRMAT processes data logs to generate visual analytics on the government portal.

```mermaid
flowchart TD
    Raw[Usage Logging: Time, Crop, Acreage] --> DB[(SQLite DB)]
    DB --> Agg[SQL SUM/COUNT Aggregators]
    
    subgraph Data Calculations
        Agg --> K[KPI Summary: Total Hours, Connected Assets]
        Agg --> R[Regional Stats: State/District Usage Hours]
        Agg --> M[Machine stats: Type & Status Distributions]
    end
    
    K --> JSON[/api/stats/summary API]
    R --> ChartR[Chart.js: State-wise Bar Charts]
    M --> ChartM[Chart.js: Pie/Doughnut Charts]
    
    JSON --> V2[S.M.A.R.T Dashboard Numbers]
    ChartR --> Reg[Regional Analytics Page]
    ChartM --> Mach[Machine Analytics Page]
```

### Cumulative Aggregations Formulae
* **Total Usage Hours**: Calculated as the sum of recorded usage hours per machine:
  $$\text{Total Hours} = \sum (\text{end\_time} - \text{start\_time})$$
* **District Usage**: Formulated by joining CHC and Machine entities:
  ```sql
  SELECT district, SUM(total_hours_used) FROM chc JOIN machine ON ... GROUP BY district;
  ```
* **Average Monthly Usage**: Compiled during DB seed operations or real-time inserts as total lifetime hours divided by operation lifecycle span.

---

# Error Handling

CRMAT manages runtime exceptions and input validation errors using Flask patterns:

### 1. Database Entity Resolution
Routes use `get_or_404(id)` hooks. When an invalid machine ID or booking ID is queried, the execution halts and raises an HTTP 404 response.

### 2. Form Input Validation
Validation blocks are wrapped in `try-except` blocks. For example, dates submitted in search forms are validated as follows:
```python
try:
     start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
     end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
except ValueError:
     flash('Invalid date format. Please try again.', 'danger')
     return render_template('public/booking_form.html', machine=machine)
```
Form errors flash validation alerts to the user session, and the request is safely redirected.

### 3. API Route Protections
The REST endpoints catch general execution faults, returning standard JSON objects with error parameters and HTTP 500 status codes:
```python
except Exception as e:
    return jsonify({"error": str(e)}), 500
```

---

# Security

CRMAT implements security best practices to protect institutional data:

```
┌──────────────────────────────────────────────────────────────┐
│                  CRMAT Security Protections                  │
├──────────────────┬───────────────────────────────────────────┤
│ Encryption       │ PBKDF2 Werkzeug password hashing          │
├──────────────────┼───────────────────────────────────────────┤
│ Session Security │ Secure HTTPOnly cookie, SameSite=Lax      │
├──────────────────┼───────────────────────────────────────────┤
│ Access Control   │ Strict RBAC custom routing decorators     │
├──────────────────┼───────────────────────────────────────────┤
│ Clickjacking     │ X-Frame-Options: DENY                     │
├──────────────────┼───────────────────────────────────────────┤
│ MIME-Sniffing    │ X-Content-Type-Options: nosniff           │
├──────────────────┼───────────────────────────────────────────┤
│ Transport        │ HSTS Strict-Transport-Security            │
├──────────────────┼───────────────────────────────────────────┤
│ Session Expiry   │ 1-hour idle timeout middleware            │
└──────────────────┴───────────────────────────────────────────┘
```

* **SQL Injection Prevention**: Built entirely on SQLAlchemy ORM parameters, converting queries into parameterized prepared statements.
* **Privilege Validation**: Every CHC Admin route verifies the targeted machine's ID matches the administrator's assigned `chc_id`, preventing horizontal privilege escalation attacks.
* **Cache Control**: Authentic routes include cache-prevention headers to remove personal tracking details from public computer caches:
  ```http
  Cache-Control: no-cache, no-store, must-revalidate
  Pragma: no-cache
  Expires: 0
  ```

---

# Configuration

Application settings are located in [config.py](file:///C:/--Files--/Programming/GitHub/crm_machine_tracker/config.py) and configured via environment variables.

| Variable | Key in Config Class | Default Value | Description |
| :--- | :--- | :--- | :--- |
| `SECRET_KEY` | `SECRET_KEY` | `dev-secret-key-change-in-production` | Secret salt key used for encryption of session variables. |
| `DATABASE_URL` | `SQLALCHEMY_DATABASE_URI` | `sqlite:///database.db` | Connection URI path pointing to SQL backend. |
| - | `SQLALCHEMY_TRACK_MODIFICATIONS` | `False` | Disables SQLAlchemy event modification tracking to save resources. |

---

# Installation

Follow these steps to set up a local development environment.

### Prerequisites
* Python 3.8 or higher installed on your system.
* Pip (Python package installer).

### Step 1: Clone the Repository
```bash
git clone https://github.com/AbhishekYadav2207/crm_machine_tracker.git
cd crm_machine_tracker
```

### Step 2: Set Up Virtual Environment
Create and activate a Python virtual environment to isolate project dependencies:

**On Windows:**
```powershell
python -m venv venv
.\venv\Scripts\activate
```

**On macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Required Dependencies
Install all required modules from the manifest:
```bash
pip install -r requirements.txt
```

### Step 4: Initialize and Seed the Database
Execute the database initialization and seed script to generate tables, test accounts, and historical usage logs:
```bash
python seed_data.py
```
This flushes any existing database and generates the developer reference data sheet: [seeded_data_reference.json](file:///C:/--Files--/Programming/GitHub/crm_machine_tracker/seeded_data_reference.json).

---

# Running the Project

### Local Development Server
To launch the Flask built-in development server locally:
```bash
python app.py
```
By default, the server runs in debug mode:
* Access the portal at: `http://127.0.0.1:5000/`

#### Development Test Accounts
You can log in to the dashboards using these seeded credentials:
* **Government Admin**:
  * Username: `govt_admin`
  * Password: `admin123`
* **Karnal CHC Admin**:
  * Username: `admin_karnal`
  * Password: `password123`
* **Ludhiana CHC Admin**:
  * Username: `admin_ludhiana`
  * Password: `password123`

---

# Testing

CRMAT includes standard testing structures.

### Test Directory Layout
```directory
tests/
├── __init__.py
├── conftest.py          # Pytest fixtures and app context setup
├── test_auth.py         # Tests for login, logout, and session expiry
├── test_bookings.py     # Tests for bookings approvals and handover transactions
└── test_security.py     # Tests for security headers and RBAC decorators
```

### Running Tests
To execute the test suite using `unittest` or `pytest`:

```bash
# Run tests with python unittest
python -m unittest discover -s tests

# Run tests with pytest (if installed)
pytest
```

---

# Future Improvements

These planned improvements align with the existing modules:
1. **Real-time Telemetry Integration**: Extend the `MachineUsage` model to store GPS logs and engine telemetry parameters (fuel consumption, RPM).
2. **SMS Notification Gateway**: Replace the simulation email helper in `utils.py` with an SMS API (e.g., Twilio or CDAC Mobile Seva Gateway) to alert farmers without internet access.
3. **Automated Maintenance Scheduling**: Add a background daemon checking `total_hours_used` to flag machine status as `Maintenance` automatically once usage exceeds 100 hours.
4. **Interactive GIS Mapping**: Integrate Leaflet.js on the public page search to display CHC clusters and machine counts on a regional map.

---

# Contributing

We welcome contributions from agricultural engineers and software developers.

1. **Fork** the repository on GitHub.
2. Create a new feature branch: `git checkout -b feature/your-feature-name`
3. **Commit** your changes with clear messages: `git commit -m 'Add support for GIS mapping'`
4. **Push** to the branch: `git push origin feature/your-feature-name`
5. Submit a **Pull Request** targeting the main branch.

---

# License

This project is licensed under the MIT License. See the [LICENSE](file:///C:/--Files--/Programming/GitHub/crm_machine_tracker/LICENSE) file for more information.

---

# Acknowledgements

* **Ministry of Agriculture & Farmers Welfare**, Government of India, for the Crop Residue Management Scheme guidelines.
* **Faker Library Developers** for mock generator inputs used in data seeding.
* **Chart.js Team** for client analytics rendering capabilities.
