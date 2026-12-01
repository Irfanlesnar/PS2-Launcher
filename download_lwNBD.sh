#!/bin/bash
set -e

# Download the lwNBD dependency at the exact revision expected by this OPL tree.
REPO_URL="https://github.com/bignaux/lwNBD.git"
REPO_FOLDER="modules/network/lwNBD"
COMMIT="15f1c14536d662e2e00d38d0aa91ef24149e8b96"

if [ ! -d "$REPO_FOLDER/.git" ]; then
    rm -rf "$REPO_FOLDER"
    git clone "$REPO_URL" "$REPO_FOLDER"
fi

git -C "$REPO_FOLDER" fetch origin
git -C "$REPO_FOLDER" checkout --detach "$COMMIT"
