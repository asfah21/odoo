# Odoo IT Management Suite

![Odoo 18](https://img.shields.io/badge/Odoo-18.0-714B67?logo=odoo&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Status](https://img.shields.io/badge/Status-In--Migration-orange)

A scalable and modular IT Management solution built for **Odoo 18**. This project is designed to handle IT operations starting from department management to asset tracking with a high degree of extensibility.

## 🚀 Key Features

-   **Modular Architecture**: Built with a "Core & Extensions" approach for maximum scalability.
-   **IT Department Core**: Centralized management of IT units, codes, and managers.
-   **Asset Management**: Specialized tracking of hardware, software, and licenses with assignment status.
-   **Dockerized Environment**: Ready-to-go environment for development and production.

---

## 🏗 Project Structure

This project follows the Odoo Best Practices for modular development:

-   **[`it_department`](/addons/it_department)**: The **Core Module**. Contains base configurations, menus, and centralized security for all IT-related operations.
-   **[`it_department_asset`](/addons/it_department_asset)**: A sub-module for specialized Asset Management. Depends on the Core module.
-   **`it_asset` (Legacy)**: The original monolithic module, currently running on server but scheduled for deprecation in favor of the new modular structure.

---

## 🛠 Tech Stack

-   **Framework**: Odoo 18
-   **Language**: Python 3.10+
-   **Frontend**: XML (Odoo views & actions)
-   **Database**: PostgreSQL
-   **Orchestration**: Docker & Docker-Compose

---

## ⚙️ Getting Started

### Prerequisites
-   Docker and Docker Compose
-   Odoo 18 compatible database

### Local Development
1. Clone the repository.
2. Ensure your `docker-compose.yml` points to the correct database credentials.
3. Start the containers:
   ```bash
   docker-compose up -d
   ```
4. Access Odoo at `http://localhost:8069`.
5. Update the App list and install **IT Department Core** (`it_department`).

---

## 🚀 Frontend auto-deploy (VPS + Docker)

The public portals live in `frontend/home` (`/ui/home`) and `frontend/helpdesk` (`/ui/ticket`). Their production builds are served by Odoo from:

- `addons/it_asset_home_portal/static/home`
- `addons/it_asset_ticketing_portal/static/helpdesk`

Install the Git hook once on the VPS:

```bash
chmod +x scripts/deploy-frontend.sh scripts/install-git-hooks.sh
./scripts/install-git-hooks.sh
```

After that, `git pull origin main` automatically:

1. Detects whether `frontend/home` or `frontend/helpdesk` changed.
2. Builds the changed app with the `node:22-alpine` Docker image.
3. Syncs the build into the matching addon `static` directory.
4. Leaves old hashed assets in place to avoid 404s during deployment.

Deployment log: `logs/frontend-deploy.log`.

Manual deploy (builds both apps):

```bash
./scripts/deploy-frontend.sh
```

Useful options:

```bash
FORCE=1 ./scripts/deploy-frontend.sh          # build both even without changes
RESTART_ODOO=1 ./scripts/deploy-frontend.sh   # restart docker compose odoo after copy
```

Requirements:

- The `odoo` compose service must mount `./addons:/mnt/extra-addons`.
- The deploy user must be able to run Docker and write to the addon `static` directories. Otherwise the script uses passwordless `sudo -n`.
- Use merge-style pulls (`git config pull.rebase false`) so the `post-merge` hook runs.

---

## 📋 Roadmap & Migration
This project is currently in the process of migrating logic from `it_asset` to the new `it_department` ecosystem.
- [x] Create IT Department Core.
- [x] Create IT Department Asset (Sub-module).
- [ ] Migrate Master Data from Legacy.
- [ ] Deprecate `it_asset` module.

---

## 📄 Documentation
Detailed technical documentation and directory mapping can be found in [DOCUMENTATION.MD](./DOCUMENTATION.MD).

---

## 🤝 Maintenance
Designed and maintained with focus on Odoo modularity and clean code.
