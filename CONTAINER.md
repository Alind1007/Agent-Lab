# Run the read-only experiment explorer

The local Docker image serves the matched booking explorer and the recorded feedback comparisons through FastAPI. It replays the bundled public decisions on startup. It does not download weights, call models or serve files from your working directory. The [offline demos](REPRODUCING.md#separate-offline-archives) cover the separate intent and clarification studies.

## Build and run

Use Docker with BuildKit and Linux containers. Run from the repository root.

~~~sh
docker build -t agentlab-explorer:local .
docker run --rm --pull=never --read-only --cap-drop=ALL --security-opt=no-new-privileges -p 127.0.0.1:8000:8000 agentlab-explorer:local
~~~

Open [the local explorer](http://127.0.0.1:8000/) once the server starts. Press Ctrl+C to stop it. If port 8000 is busy, change the first port in the mapping and open that port. Keep the 127.0.0.1 binding. The app has no authentication.

The first build needs access to the pinned Python base image and PyPI. The build installs uv 0.13.9 and resolves only the dashboard dependency group from uv.lock in locked mode. The final image runs as UID and GID 10001 and includes only the selected application files, public evidence, licenses and runtime dependencies. The Docker build context defaults to excluding every file except those named in .dockerignore. Use a clean checkout because changes to an allowed file will be included.

Some managed networks require a local certificate authority for package downloads. If the build fails with a certificate verification error, supply a trusted PEM **CA bundle** with the public roots needed by the build. The following example uses the Debian host trust store. The optional mount exists only during the dependency installation step. Never supply private keys.

~~~sh
docker build --secret id=ca_bundle,src=/etc/ssl/certs/ca-certificates.crt -t agentlab-explorer:local .
~~~

## Check against the host replay

~~~sh
python -m scripts.container_check
~~~

Requires Python 3.12 on the host and a running local Docker engine. Optionally pass a different local image name. The check starts a temporary container with a read-only root filesystem, no external network and no published ports. It waits for the health check, verifies the non-root identity, then compares the HTML, summary, two feedback responses and 24 case responses to the host Python replay. It also checks unknown-case and disallowed-method behavior and stops the test container.

The default verification suite checks the allowed build files and compares response digests with the in-process API. It does not require a Docker daemon. Run the separate container check after changing packaging or dependencies. The image was exercised on Linux x86-64 with rootless Docker. Other platforms require their own runtime checks.
