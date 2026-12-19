# Optional container and private Cloud Run exercise

These instructions have not been executed in the sample run. Use a separate development project with billing approved. Builds, compute and stored images may incur charges. No credentials belong in this folder.

## Local container

```sh
docker build -t digitops .
docker run --rm -p 127.0.0.1:8080:8080 digitops
```

Repeat the README probes on port 8080. The image trains and validates during build, then runs as a nonroot user. It contains only the selected model. For real releases, promote a prebuilt and signed artifact and pin image digests.

## Private deployment

Use an authenticated Google Cloud CLI with a dedicated project and the permissions and APIs described in the [source deployment guide](https://cloud.google.com/run/docs/deploying-source-code). Use a new service name. The following Bash commands require setting PROJECT to the approved project ID.

```sh
set -eu
: "${PROJECT:?Set PROJECT first}"
REGION=asia-southeast1
gcloud run deploy digitops-lab --project "$PROJECT" --source . --region "$REGION" --no-allow-unauthenticated --max-instances 1 --memory 1Gi
URL=$(gcloud run services describe digitops-lab --project "$PROJECT" --region "$REGION" --format='value(status.url)')
curl -fsS -H "Authorization: Bearer $(gcloud auth print-identity-token)" "$URL/ready"
curl -fsS -H "Authorization: Bearer $(gcloud auth print-identity-token)" -H 'Content-Type: application/json' -d @example.json "$URL/predict"
gcloud run revisions list --service digitops-lab --region "$REGION" --project "$PROJECT"
```

Record the revision, model ID, response and date. Never save the identity token. Compare the model version returned by /ready with /predict. Review logs and counters. A service restart resets local monitoring.

## Revision rollback

Only after a second deployment with a verified previous healthy revision, set PREVIOUS to the exact old revision from the list. Consult [Cloud Run traffic management](https://cloud.google.com/run/docs/rollouts-rollbacks-traffic-migration).

```sh
: "${PREVIOUS:?Choose the verified revision}"
gcloud run services update-traffic digitops-lab --project "$PROJECT" --region "$REGION" --to-revisions "$PREVIOUS=100"
```

Repeat both probes. Confirm the expected previous version and compare error rates. Explicitly select the desired revision for subsequent traffic changes. Local pointer rollback and Cloud Run revision rollback are separate exercises.

## Cleanup

After preserving evidence, remove only the dedicated lab service if no longer needed. Review the generated Artifact Registry images and build storage for remaining costs. Keep shared repositories intact.

```sh
gcloud run services delete digitops-lab --project "$PROJECT" --region "$REGION"
```
