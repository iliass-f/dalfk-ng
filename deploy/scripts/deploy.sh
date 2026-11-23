#!/usr/bin/env bash
# The owner's one command (Story 4.1).
#
#   ./deploy/scripts/deploy.sh
#
# It sources the owner's provision.env (outside the repo), installs the
# pinned Ansible collections, and runs the site playbook:
#
#   provision -> harden -> docker -> stack -> seed-restore
#
# The same command is the redeploy path forever: provision reuses the
# existing tagged dalfk-ng droplet (create-only, never modifying it), and
# seed-restore skips the import once /srv/dalfk/.seeded exists.
#
# Inputs (see deploy/provision.env.example):
#   DALFK_PROVISION_ENV  default ~/.dalfk-secrets/provision.env
#   DEPLOY_SSH_PRIVATE_KEY_FILE  optional: key used for the droplet SSH
#   DEPLOY_EXTRA_ARGS  optional extra ansible-playbook arguments

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PROVISION_ENV="${DALFK_PROVISION_ENV:-$HOME/.dalfk-secrets/provision.env}"

if [ -f "$PROVISION_ENV" ]; then
  # shellcheck disable=SC1090
  set -a
  . "$PROVISION_ENV"
  set +a
else
  echo "[deploy] no $PROVISION_ENV; using the current environment" >&2
fi

if [ -n "${DEPLOY_SSH_PRIVATE_KEY_FILE:-}" ]; then
  export ANSIBLE_PRIVATE_KEY_FILE="$DEPLOY_SSH_PRIVATE_KEY_FILE"
fi

# Make the repo's ansible.cfg authoritative regardless of the caller's CWD
# (the one-command wrapper is CWD-independent). Its host_key_checking=False
# is deliberate: the first connection is to a droplet this playbook itself
# just created (TOFU), and batch-mode SSH cannot answer a host-key prompt.
export ANSIBLE_CONFIG="$ROOT/deploy/ansible/ansible.cfg"

if ! command -v ansible-playbook >/dev/null 2>&1; then
  echo "[deploy] ansible-playbook is not installed." >&2
  echo "[deploy] Install it first: python3 -m pip install --user ansible" >&2
  exit 1
fi

ansible-galaxy collection install -r "$ROOT/deploy/ansible/requirements.yml"

# shellcheck disable=SC2086
exec ansible-playbook \
  -i "$ROOT/deploy/ansible/inventory.ini" \
  "$ROOT/deploy/ansible/site.yml" \
  ${DEPLOY_EXTRA_ARGS:-}
