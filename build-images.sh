#!/bin/bash

#
# Copyright (C) 2023 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

# Terminate on error
set -e

# Prepare variables for later use
images=()
# The image will be pushed to GitHub container registry
repobase="${REPOBASE:-ghcr.io/stephdl}"
# Configure the image name
reponame="cryptpad"
dex_image="ghcr.io/dexidp/dex:v2.46.1"
cryptpad_image="docker.io/cryptpad/cryptpad:version-2026.10.1"
# The plugin and CryptPad move together: see renovate.json
# renovate: datasource=github-tags packageName=cryptpad/sso
sso_version=1.0.0
# Node.js 25+ no longer ships Corepack, install it from npm
# renovate: datasource=npm packageName=corepack
corepack_version=0.36.0

# Show the CryptPad version in the About page: the module version does not tell it
cryptpad_version="${cryptpad_image##*:version-}"
metadata_file="ui/public/metadata.json"
metadata_backup=$(mktemp)
cleanup() {
    cp "${metadata_backup}" "${metadata_file}"
    rm -f "${metadata_backup}"
}
cp "${metadata_file}" "${metadata_backup}"
trap cleanup EXIT
jq --arg v "${cryptpad_version}" \
   '.upstream_name |= gsub("version set automatically"; $v)' \
   "${metadata_file}" > "${metadata_file}.tmp" && mv "${metadata_file}.tmp" "${metadata_file}"

# CryptPad image with the SSO plugin, see cryptpad-app/Containerfile
buildah build --force-rm --layers --jobs "$(nproc)" \
    --tag "${repobase}/cryptpad-app" \
    --build-arg "CRYPTPAD_IMAGE=${cryptpad_image}" \
    --build-arg "SSO_VERSION=${sso_version}" \
    cryptpad-app
images+=("${repobase}/cryptpad-app")

# Create a new empty container image
container=$(buildah from scratch)

# Reuse existing nodebuilder-cryptpad container, to speed up builds
if ! buildah containers --format "{{.ContainerName}}" | grep -q nodebuilder-cryptpad; then
    echo "Pulling NodeJS runtime..."
    buildah from --name nodebuilder-cryptpad -v "${PWD}:/usr/src:Z" docker.io/library/node:26.13.1-slim
    buildah run nodebuilder-cryptpad sh -c "npm install -g corepack@${corepack_version} && corepack enable"
fi

echo "Build static UI files with node..."
buildah run \
    --workingdir=/usr/src/ui \
    --env="NODE_OPTIONS=--openssl-legacy-provider" \
    nodebuilder-cryptpad \
    sh -c "yarn install && yarn build"

# Add imageroot directory to the container image
buildah add "${container}" imageroot /imageroot
buildah add "${container}" ui/dist /ui

buildah config --entrypoint=/ \
    --label="org.nethserver.authorizations=traefik@node:routeadm cluster:accountconsumer" \
    --label="org.nethserver.tcp-ports-demand=3" \
    --label="org.nethserver.rootfull=0" \
    --label="org.nethserver.min-core=3.20.1" \
    --label="org.nethserver.images=${repobase}/cryptpad-app:${IMAGETAG:-latest} ${dex_image}" \
    --label="org.nethserver.volumes=blob data datastore" \
    "${container}"
# Commit the image
buildah commit "${container}" "${repobase}/${reponame}"

# Append the image URL to the images array
images+=("${repobase}/${reponame}")

#
# NOTICE:
#
# It is possible to build and publish multiple images.
#
# 1. create another buildah container
# 2. add things to it and commit it
# 3. append the image url to the images array
#

#
# Setup CI when pushing to Github. 
# Warning! docker::// protocol expects lowercase letters (,,)
if [[ -n "${CI}" ]]; then
    # Set output value for Github Actions
    printf "images=%s\n" "${images[*],,}" >> "${GITHUB_OUTPUT}"
else
    # Just print info for manual push
    printf "Publish the images with:\n\n"
    for image in "${images[@],,}"; do printf "  buildah push %s docker://%s:%s\n" "${image}" "${image}" "${IMAGETAG:-latest}" ; done
    printf "\n"
fi
