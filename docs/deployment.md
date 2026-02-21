# Deployment

The project is deployed to remote server using Docker Compose. The project expects you to have a Traefik proxy handling communication to the outside world and HTTPS certificates.

The Traefik proxy can be shared between staging and production environments.

The deployment could be done manually but for convinience the depolyment is handled via Github Actions. There are two environments, `staging` and `production`.

## Preparation

* Have a remote server ready and available.
* Configure the DNS records of your domain to point to the IP of the server you just created.
* Configure a wildcard subdomain for your domain, so that you can have multiple subdomains for different services, e.g. `*.celestscope.com`.
* Install and configure [Docker](https://docs.docker.com/engine/install/) on the remote server (Docker Engine, not Docker Desktop).

### Monitoring Public Network

The monitoring stack running on the remote server expect a Docker "public network" named `monitoring` to communicate with the services.

To create a Docker "public network" named `monitoring` run the following command in your remote server:

```bash
docker network create monitoring
```

### Install GitHub Actions Runner

* On your remote server, create a user for your GitHub Actions:

```bash
sudo adduser github
```

* Add Docker permissions to the `github` user:

```bash
sudo usermod -aG docker github
```

* Temporarily switch to the `github` user:

```bash
sudo su - github
```

* Go to the `github` user's home directory:

```bash
cd
```

* [Install a GitHub Action self-hosted runner following the official guide](https://docs.github.com/en/actions/hosting-your-own-runners/managing-self-hosted-runners/adding-self-hosted-runners#adding-a-self-hosted-runner-to-a-repository).

* When asked about labels, add a label for the environment, e.g. `production`. You can also add labels later.

After installing, the guide would tell you to run a command to start the runner. Nevertheless, it would stop once you terminate that process or if your local connection to your server is lost.

To make sure it runs on startup and continues running, you can install it as a service. To do that, exit the `github` user and go back to the `root` user:

```bash
exit
```

After you do it, you will be on the previous user again. And you will be on the previous directory, belonging to that user.

Before being able to go the `github` user directory, you need to become the `root` user (you might already be):

```bash
sudo su
```

* As the `root` user, go to the `actions-runner` directory inside of the `github` user's home directory:

```bash
cd /home/github/actions-runner
```

* Install the self-hosted runner as a service with the user `github`:

```bash
./svc.sh install github
```

* Start the service:

```bash
./svc.sh start
```

* Check the status of the service:

```bash
./svc.sh status
```

You can read more about it in the official guide: [Configuring the self-hosted runner application as a service](https://docs.github.com/en/actions/hosting-your-own-runners/managing-self-hosted-runners/configuring-the-self-hosted-runner-application-as-a-service).

## Traefik

We need a Traefik proxy to handle incoming connections and HTTPS certificates.

You need to do these next steps only once but keep in mind that changes to traefik are not deployed automatically. You need to sync the `docker-compose.traefik.yml` file to your server and restart the traefik container.

To sync both Traefik and monitoring configs, use the sync script:

```bash
./scripts/sync-infra.sh user@your-server.example.com
```

### Traefik Docker Compose

* Create a remote directory to store your Traefik Docker Compose file:

```bash
mkdir -p /home/celestscope/traefik-public/
```

Copy the Traefik Docker Compose file to your server. You could do it by running the command `rsync` in your local terminal:

```bash
rsync -a docker-compose.traefik.yml your-server.example.com:/home/celestscope/traefik-public/docker-compose.yml
```

### Traefik Public Network

This Traefik will expect a Docker "public network" named `traefik-public` to communicate with your stack(s).

This way, there will be a single public Traefik proxy that handles the communication (HTTP and HTTPS) with the outside world, and then behind that, you could have one or more stacks with different domains, even if they are on the same single server.

To create a Docker "public network" named `traefik-public` run the following command in your remote server:

```bash
docker network create traefik-public
```

### Traefik Environment Variables

The Traefik Docker Compose file expects some environment variables to be defined in `.env` file.

Create `.env` file with content:

```env
DOMAIN=celestscope.com
USERNAME=celestscope
HASHED_PASSWORD='$apr1$dasdas$fsafasfasfasfa'
EMAIL=email@otherdomain.com
VPN_CIDR=192.168.0.0/24
```

Where

* DOMAIN is the domain for this environment
* USERNAME is the username for HTTP basic auth for Traefik Dashboard
* Email is the email used for SSL Certificates
  * You need to set email from different domain, an email `@celestscope.com` won't work.
* HASHED_PASSWORD is the hashed password for HTTP basic auth.
  * Password can be generated by `openssl rand -hex 32`
  * Hashed version can be generated by `openssl passwd -apr1`
* VPN_CIDR is the CIDR range to allowlist for accessing internal resources.

### Start the Traefik Docker Compose

Go to the directory where you copied the Traefik Docker Compose file in your remote server:

```bash
cd /home/celestscope/traefik-public/
```

Now with the environment variables set and the `docker-compose.yml` in place, you can start the Traefik Docker Compose running the following command:

```bash
docker compose up -d
```

## Github environment

On your repository, configure secrets for the environment variables you need, the same ones described above, including `SECRET_KEY`, etc. Follow the [official GitHub guide for setting repository secrets](https://docs.github.com/en/actions/security-guides/using-secrets-in-github-actions#creating-secrets-for-a-repository).


The following environment variables are required:

* `BACKEND_CORS_ORIGINS` (e.g. `https://dev.celestscope.com`), note that FRONTEND_HOST is included automatically
* `DOMAIN` (e.g. `dev.celestscope.com`)
* `STACK_NAME` (e.g. `staging`)
* `EMAILS_FROM_EMAIL` (e.g. `noreply@celestscope.com`)
* `CONTACT_EMAIL` (e.g. `contact@celestscope.com`)
* `ADMIN_EMAIL` (e.g. `admin@celestscope.com`)
* `FRONTEND_HOST` (e.g. `https://dev.celestscope.com`)
* `STORAGE_S3_ACCESS_KEY`
* `STORAGE_S3_BUCKET`
* `STORAGE_S3_ENDPOINT` (e.g. `https://hel1.your-objectstorage.com`)
* `POSTGRES_DB` (e.g. `celestscope`)
* `POSTGRES_USER` (e.g. `postgres`)
* `VAPID_CLAIM_EMAIL` (e.g. `push-staging@celestscope.com`)
* `VAPID_PUBLIC_KEY`

And the following secrets are needed:

* `FIRST_SUPERUSER`
* `FIRST_SUPERUSER_PASSWORD`
* `POSTGRES_PASSWORD`
* `SECRET_KEY` (`openssl rand -hex 64`)
* `SMTP_USER`
* `SMTP_PASSWORD`
* `VAPID_PRIVATE_KEY`
* `STORAGE_S3_SECRET_KEY`
* `ALTCHA_HMAC_KEY` (`openssl rand -hex 32`, optional—falls back to SECRET_KEY)
* `ANTHROPIC_API_KEY`
* `SENTINEL_HUB_INSTANCE_ID`

### Main Traefik Dashboard

Traefik UI: `https://traefik.celestscope.com`

### Production

Frontend: `https://celestscope.com`

Backend API docs: `https://api.celestscope.com/docs`

Backend API base URL: `https://api.celestscope.com`

### Staging

Frontend: `https://dev.celestscope.com`

Backend API docs: `https://api.dev.celestscope.com/docs`

Backend API base URL: `https://api.dev.celestscope.com`

## Monitoring Stack (Production Only)

The monitoring stack includes Prometheus, Grafana, Loki, Promtail, and Node Exporter.

### Monitoring Network

This is required and should be created on the server before the traefik stack can be started, see `Monitoring Public Network` section.

### Sync Monitoring Files

Use the sync script to copy Traefik, monitoring and backup configs:

```bash
make sync-infra RESTART_CONTAINER=none
```

### Monitoring Environment Variables

Create `/home/celestscope/monitoring/.env` with:

```env
DOMAIN=celestscope.com
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=your-secure-password-here
```

Generate a secure password with:

```bash
openssl rand -hex 32
```

### Start the Monitoring Stack

```bash
cd /home/celestscope/monitoring/
docker compose up -d
```

### Redeploy Application Stack

After starting the monitoring stack, redeploy the application via GitHub Actions to pick up the network changes.

### Grafana Dashboard

Grafana: `https://grafana.celestscope.com`

## Backups

The project includes an automatic backup system that runs daily. It backs up the Postgres database using `pg_dump`, stores snapshots using Restic, and mirrors the repository to Hetzner S3.

### Setup

First make sure the configurations are available on the remote server:

```bash
make sync-infra RESTART_CONTAINER=backup
```

Then add `.env` file to `/home/celestscope/backup/` by copying and modifying the `backup/.env.example` file.

### Manual Backup

```bash
make backup ENV=remote     # on remote server
make backup ENV=local      # locally (dev)
```

### List Snapshots

```bash
make backup-list ENV=remote       # remote container volume
make backup-list ENV=local        # local container volume
make backup-list ENV=remote-s3    # S3 repo from remote server
make backup-list ENV=local-s3     # S3 repo from local
```

### Restore

```bash
make backup-restore SNAPSHOT=<id> ENV=remote       # remote container volume
make backup-restore SNAPSHOT=<id> ENV=local        # local container volume
make backup-restore SNAPSHOT=<id> ENV=remote-s3    # S3 repo from remote server
make backup-restore SNAPSHOT=<id> ENV=local-s3     # S3 repo from local
```

This extracts the dump from restic and restores it directly to the database using `pg_restore --clean --if-exists`.

## Releasing

Releases follow [Semantic Versioning](https://semver.org/) and are documented in [CHANGELOG.md](../CHANGELOG.md) following the [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) format.

### Release Process

1. **Add changes to the changelog** under `[Unreleased]` during development:

   ```markdown
   ## [Unreleased]

   ### Added
   - New feature description

   ### Fixed
   - Bug fix description
   ```

2. **Create the release**:

   ```bash
   make release VERSION=minor
   # or specific version
   make release VERSION=0.2.0
   ```

   This will:
   - Move `[Unreleased]` content to a new `[0.2.0]` section with today's date
   - Update version in `pyproject.toml` and `package.json`
   - Commit and push changes
   - Trigger the GitHub Actions release workflow
   - Create git tag and GitHub release
   - Deploy to production automatically

3. **Release from GitHub Actions (optional)**:

   Use the `Prepare Release` workflow (`.github/workflows/prepare-release.yml`) when you want the full release flow in CI. It runs the same preparation script, commits and pushes the version/changelog updates, and then invokes the `Release` workflow.

### Preview Release

To see what would be released without making changes:

```bash
make release-check VERSION=minor
```

### Production Deployment

Production deployments are triggered automatically when a GitHub release is published. The `deploy-production.yml` workflow handles the deployment to the production server.
