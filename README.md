# Cloud Resume Challenge on AWS

A serverless resume website with a live visitor counter, deployed automatically from GitHub with no stored AWS keys.

**Live site:** https://d3bxaibirf55f.cloudfront.net

![Live resume site with visitor counter](docs/screenshots/live-site.png)

## Architecture

```mermaid
flowchart LR
    V([Visitor]) -->|HTTPS| CF[CloudFront]
    CF -->|OAC| S3[(S3 bucket<br/>private)]
    V -.->|"JS fetch /counter"| APIGW[API Gateway<br/>HTTP API]
    APIGW --> L[Lambda<br/>Python 3.12]
    L --> DDB[(DynamoDB<br/>visitor count)]

    GH[GitHub Actions] -->|OIDC, no keys| IAM{{IAM role}}
    IAM -->|s3 sync + invalidate| S3
    IAM -->|update function code| L
```

**Frontend:** a static HTML/CSS resume in a private S3 bucket. CloudFront serves it over HTTPS, and Origin Access Control (OAC) is the only thing allowed to read the bucket.

**Backend:** the page calls an API Gateway HTTP API route (`/counter`). It invokes a Python Lambda that atomically increments a counter item in DynamoDB and returns the new count.

**CI/CD:** two GitHub Actions workflows authenticate to AWS using OIDC, so there are no long-lived access keys in the repo or in GitHub secrets.

## Stack

| Layer | Service |
|---|---|
| Hosting | S3 (private) + CloudFront with OAC |
| API | API Gateway (HTTP API) |
| Compute | Lambda (Python 3.12, boto3) |
| Database | DynamoDB (on-demand) |
| CI/CD | GitHub Actions with OIDC |
| Testing | pytest with a mocked DynamoDB table |

## Repository layout

```
.
├── frontend/
│   └── index.html            # the resume page
├── backend/
│   ├── lambda_function.py    # visitor counter handler
│   ├── tests/                # pytest unit tests
│   ├── pytest.ini
│   └── requirements-dev.txt
├── docs/screenshots/         # evidence images used in this README
└── .github/workflows/
    ├── frontend.yml          # sync to S3 + CloudFront invalidation
    └── backend.yml           # test, then deploy the Lambda
```

## CI/CD pipelines

**Frontend** (`frontend.yml`) runs when anything in `frontend/` changes on `main`:
1. Assume the AWS role through OIDC.
2. `aws s3 sync` the site to the bucket.
3. Create a CloudFront invalidation so changes show up straight away.

![Frontend pipeline run](docs/screenshots/actions-frontend.png)

**Backend** (`backend.yml`) runs when anything in `backend/` changes on `main`:
1. Run the pytest suite. The deploy job only starts if the tests pass.
2. Package and upload the Lambda code.
3. Wait for the function update to complete.

![Backend pipeline run](docs/screenshots/actions-backend.png)

## Tests

The Lambda tests mock the DynamoDB table, so they run offline and never touch real data. They check that the handler returns HTTP 200 with the new count, that it increments the right item by exactly one, and that CORS and JSON headers are present.

```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements-dev.txt
pytest -v
```

![pytest output](docs/screenshots/pytest.png)

## Security decisions

- **Private bucket.** Public access is fully blocked. CloudFront reaches it through OAC, and the bucket policy only trusts this one distribution.
- **Keyless deployments.** GitHub Actions assumes an IAM role via OIDC. The trust policy is locked to this repository and the `main` branch.
- **Least privilege.** The deploy role can only sync this bucket, invalidate this distribution and update this one function. The Lambda's role can only run `UpdateItem` on its one DynamoDB table.

## Lessons learned

- A CloudFront `AccessDenied` on a private S3 origin usually means the object isn't where CloudFront expects it. A misnamed `index.html` caused mine.
- GitHub now issues OIDC tokens with a numeric-ID-based `sub` claim for some repositories. A trust policy that matches on repo name alone fails with `Not authorized to perform sts:AssumeRoleWithWebIdentity`. Check `gh api repos/<owner>/<repo>/actions/oidc/customization/sub` to see which format applies.
- CloudFront serves cached content until an invalidation completes. Add a query string such as `?nocache=123` when testing a fresh deploy.

## Roadmap

- [x] Static site on S3 behind CloudFront
- [x] Visitor counter (API Gateway, Lambda, DynamoDB)
- [x] Unit tests in CI
- [x] Keyless CI/CD with GitHub Actions
- [x] Least-privilege IAM
- [ ] Rebuild all infrastructure in Terraform
- [ ] Custom domain with Route 53

## Author

**Nkagisang Matshego**, Cloud & DevOps Engineer, Johannesburg, South Africa
[GitHub](https://github.com/NkagisangCloud) · [LinkedIn](https://www.linkedin.com/in/nkagisang-matshego-214658323)
