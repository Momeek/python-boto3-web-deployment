# AWS Cloud Automation with Python & Boto3

A collection of Python scripts that automate the provisioning of AWS infrastructure using the Boto3 SDK — no manual clicking through the AWS Console required.


## Projects

### 1. Web Server Deployment (`tooplateaws.py`)
Automates the full provisioning of a web server environment on AWS including an Application Load Balancer.

**What it provisions:**
- EC2 Key Pair for SSH access
- Security Group with SSH (port 22) and HTTP (port 80) rules
- Latest Amazon Linux 2023 AMI (fetched dynamically)
- EC2 instance (t3.micro) with Apache web server auto-configured via user data
- Application Load Balancer (internet-facing)
- Target Group and Listener connected to the EC2 instance
- Deploys the [Barista Cafe](https://www.tooplate.com) website template automatically

**Architecture:**
```
Internet → ALB (port 80) → Target Group → EC2 Instance (Apache)
```

---

### 2. S3 File Upload (`s3-test.py`)
A simple script that uploads a local file to an S3 bucket.

**What it does:**
- Prompts for a file name
- Uploads the file to a specified S3 bucket using Boto3

---

## Prerequisites

- Python 3.x
- AWS account with an IAM user
- AWS CLI configured with credentials

---

## Setup

**1. Clone the repository**
```bash
git clone https://github.com/<your-username>/awscloud.git
cd awscloud
```

**2. Create and activate a virtual environment**
```bash
python -m venv meek
source meek/Scripts/activate  # Windows
```

**3. Install dependencies**
```bash
pip install boto3 requests
```

**4. Configure AWS credentials**
```bash
aws configure
```
Enter your Access Key, Secret Key, region, and output format when prompted.

---

## Usage

**Run the web server deployment:**
```bash
python tooplateaws.py
```
Once complete, the ALB DNS name will be printed in the terminal. Open it in your browser to see the deployed website.

**Run the S3 file upload:**
```bash
python s3-test.py
```
Enter the file name when prompted.

---

## IAM Permissions Required

Your IAM user needs the following permissions:
- `AmazonEC2FullAccess`
- `AmazonS3FullAccess`
- `ElasticLoadBalancingFullAccess`

---

## Tech Stack

- Python
- Boto3 (AWS SDK for Python)
- AWS EC2, S3, ALB, Security Groups
- Amazon Linux 2023
- Apache HTTP Server

---

## Author

Built by me  — learning AWS and cloud automation one script at a time.
