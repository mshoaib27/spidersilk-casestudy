 SpiderSilk Case Study

This is my solution to the case study. a small CSV-processing web app,running i on a kops cluster keeping config seperate, deploying it across environments. I've tried to keep each tool do one job

Architecture -- (docs/architecture.png)

Overview

A user uploads a CSV. The app parses it, shows the rows in the browser, and pushes
the raw file to S3. 

Everything runs in a single pod where nginx sits in front of a
Flask app and serves its static files off a shared volume. 

The cluster is built with kops, the app config comes from Ansible, the Kubernetes objects are templated with Helm, and the S3 bucket with  Glacier lifecycle is configured via Terraform.


## How the pieces fit

**The cluster - (`kops/`). I went with four instance groups rather than one, because
in the real world you don't want everything on the same kind of node. The master is
on-demand and never touches spot — losing the control plane to a spot reclaim is not
a trade I'd make. On-demand workers handle anything that needs to stay put. There's a
pure-spot group (tainted, so only workloads that opt in land there) for the cheap,
interruptible stuff, and a mixed group that keeps one on-demand node as a floor and
fills the rest with spot. Cluster autoscaler is turned on as a kops addon and finds
the node groups by tag, so all three worker groups scale on their own. I picked the
`capacity-optimized` spot strategy on purpose — it costs a touch more than chasing the
lowest price, but it pulls from the deepest capacity pools, which means fewer 2 a.m.
interruptions.

**The pod (`helm/`, `k8s/`).** The requirement was nginx and the app in the same pod,
sharing static files over something that isn't NFS. So the two containers share an
`emptyDir` volume. An init container copies the app's CSS/JS into that volume before
anything starts — that avoids the race where nginx comes up before the files exist.
nginx serves the static files directly and proxies everything else to Flask on
localhost. A Service exposes it, and an HPA scales the pods on CPU and memory.

**Config (`ansible/`).** All the application settings live in Ansible, not in the
manifests. The role renders the right values for an environment into a small env file
and applies it as a ConfigMap; the Deployment reads it with `envFrom`. Change a setting,
re-run the playbook — you never touch a Kubernetes YAML to change app behaviour.

**Why both Ansible and Helm?** This tripped me up at first because it looks like overlap.
The rule I settled on: Ansible owns *values*, Helm owns *objects*. Helm never hard-codes an
app setting, Ansible never defines a workload. Because the Deployment pulls config through
`envFrom`, the two never step on each other. There's more on this in `TOOLING.md`.

**The app (`app/`).** A small Flask app. The CSV in this case study has no header, every
field is quoted, and the prices have inconsistent leading whitespace (`" 450.0000"`), so
the parser strips and normalises as it reads. On upload it prints the rows and ships the
raw file to S3 under `processed/YYYY/MM/DD/`. It runs under gunicorn in the container, not
the Flask dev server, and exposes `/health` for the probes.

**Storage (`terraform/`).** A private, versioned, encrypted bucket with a lifecycle rule
that walks objects down the cost curve: STANDARD_IA at 30 days, Glacier at 90, Deep Archive
at a year, deleted at two. Processed CSVs are read a lot in the first week and almost never
after, so paying hot-storage prices forever made no sense.

 Running it you local

You'll need Minikube, kubectl, Helm and Ansible.

```bash
minikube start

kubectl create secret generic webapp-secrets \
  --from-literal=AWS_ACCESS_KEY_ID=... \
  --from-literal=AWS_SECRET_ACCESS_KEY=...

# app config -> ConfigMap
ansible-playbook ansible/playbooks/deploy.yml -i ansible/inventory/hosts.yml -e target=local

# the workload
helm upgrade --install csv-webapp ./helm/csv-webapp

minikube service csv-webapp
```

For staging or prod, point Helm at the matching values file:

```bash
helm upgrade --install csv-webapp ./helm/csv-webapp -f helm/csv-webapp/values-production.yaml
```

## Building the image

```bash
docker build -t <your-dockerhub>/csv-webapp:latest app/
docker push <your-dockerhub>/csv-webapp:latest
```

Then bump the tag in `helm/csv-webapp/values.yaml`.

## Standing up the cluster

```bash
export KOPS_STATE_STORE=s3://kops-state-spidersilk
kops replace -f kops/ --force
kops update cluster spidersilk.k8s.local --yes
kops validate cluster --wait 10m
```

## The S3 bucket

```bash
cd terraform
terraform init
terraform apply -var="bucket_name=spidersilk-casestudy-csv-uploads"
```

## Things I'd fix before this went to production

I kept the list of processed files in memory to stay inside the scope of the exercise.
That's fine for a demo but it's per-replica and disappears on restart — the real version
would keep that in a shared store like DynamoDB or Redis. I'd also lock down the SSH and
API access CIDRs in the kops config (they're wide open for convenience here), and move the
AWS credentials off a static secret and onto IRSA so pods assume a role instead of holding
long-lived keys.

## Where everything lives

`kops/` cluster and node groups · `helm/` the chart · `k8s/` a plain-kubectl quickstart
· `ansible/` config management · `app/` the Flask app · `terraform/` the bucket · `docs/`
the diagram. `TOOLING.md` explains the tool boundaries; `STRUCTURE.md` has the full tree.
