 SpiderSilk Case Study

This is my solution to the case study. a small CSV-processing web app,running i on a kops cluster keeping config seperate, deploying it across environments. I've tried to keep each tool do one job

Architecture -- (docs/architecture.png)

Overview

A user uploads a CSV. The app parses it, shows the rows in the browser, and pushes
the raw file to S3. 

Everything runs in a single pod where nginx sits in front of a
Flask app and serves its static files off a shared volume. 

The cluster is built with kops, the app config comes from Ansible, the Kubernetes objects are templated with Helm, and the S3 bucket with  Glacier lifecycle is configured via Terraform.



Running it you local

You'll need Minikube, kubectl, Helm and Ansible.

minikube start

kubectl create secret generic webapp-secrets \
  --from-literal=AWS_ACCESS_KEY_ID=... \
  --from-literal=AWS_SECRET_ACCESS_KEY=...

ansible-playbook ansible/playbooks/deploy.yml -i ansible/inventory/hosts.yml -e target=local

helm upgrade --install csv-webapp ./helm/csv-webapp

minikube service csv-webapp



## Building the image

docker build -t <your-dockerhub>/csv-webapp:latest app/
docker push <your-dockerhub>/csv-webapp:latest

## setting up the cluster

export KOPS_STATE_STORE=s3://kops-state-spidersilk
kops replace -f kops/ --force
kops update cluster spidersilk.k8s.local --yes
kops validate cluster --wait 10m


## The S3 bucket

cd terraform
terraform init
