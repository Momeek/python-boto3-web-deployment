#! /usr/bin/env python3
"""
AWS Cloud Infrastructure Setup Script

This module automates the deployment of a simple AWS environment:
- creates an EC2 instance running Apache
- configures SSH and HTTP security groups
- creates an internet-facing Application Load Balancer
- deploys the Barista Cafe template from tooplate

The script uses boto3 and public IP lookup for SSH access control.
"""

import boto3
import requests
import base64

def get_public_ip():
    """
    Retrieve the public IP address of the current machine.
    
    Returns:
        str: Public IP address
    """
    return requests.get('https://api.ipify.org').text

def create_key_pair(ec2):
    """
    Create an EC2 key pair for SSH access.

    Args:
        ec2: boto3 EC2 client

    Returns:
        str: Created key pair name.
    """
    response = ec2.create_key_pair(KeyName='myy-awskeypairrr')
    print('Created key pair:', response['KeyName'])
    return 'myy-awskeypairrr'

def create_security_group(ec2, my_ip):
    """
    Create a security group with SSH (port 22) and HTTP (port 80) access.
    
    Args:
        ec2: boto3 EC2 client
        my_ip (str): IP address to allow SSH from
    
    Returns:
        str: Security group ID
    """
    sg_response = ec2.create_security_group(
        GroupName='my-awssecurityy-groups',
        Description='Security group for SSH and HTTP'
    )
    sg_id = sg_response['GroupId']
    ec2.authorize_security_group_ingress(
        GroupId=sg_id,
        IpPermissions=[
            {
                'IpProtocol': 'tcp',
                'FromPort': 22,
                'ToPort': 22,
                'IpRanges': [{'CidrIp': f'{my_ip}/32'}]
            },
            {
                'IpProtocol': 'tcp',
                'FromPort': 80,
                'ToPort': 80,
                'IpRanges': [{'CidrIp': '0.0.0.0/0'}]
            }
        ]
    )
    print(f'Security group created: {sg_id}')
    return sg_id

def get_ami_id(ec2):
    """
    Get the latest Amazon Linux 2023 AMI ID.
    
    Args:
        ec2: boto3 EC2 client
    
    Returns:
        str: AMI ID
    """
    images = ec2.describe_images(
        Owners=['amazon'],
        Filters=[
            {'Name': 'name', 'Values': ['al2023-ami-*-x86_64']},
            {'Name': 'state', 'Values': ['available']}
        ]
    )
    return sorted(images['Images'], key=lambda x: x['CreationDate'], reverse=True)[0]['ImageId']

def get_user_data_script():
    """
    Return the EC2 user data initialization script.

    The script updates packages, installs Apache and unzip, starts Apache,
    and deploys the Barista Cafe website template into the web root.

    Returns:
        str: Bash script for EC2 user data.
    """
    return """#!/bin/bash
sudo yum update -y
sudo yum install httpd unzip -y
sudo systemctl start httpd
sudo systemctl enable httpd
cd /var/www/html
wget https://www.tooplate.com/zip-templates/2137_barista_cafe.zip
unzip 2137_barista_cafe.zip
mv 2137_barista_cafe/* .
rm -rf 2137_barista_cafe.zip 2137_barista_cafe
"""

def create_instance(ec2, ami_id, sg_id, key_name, user_data_script):
    """
    Create an EC2 instance with specified configuration.
    
    Args:
        ec2: boto3 EC2 client
        ami_id (str): AMI ID
        sg_id (str): Security group ID
        key_name (str): Key pair name
        user_data_script (str): User data script
    
    Returns:
        str: Instance ID
    """
    encoded_user_data = base64.b64encode(user_data_script.encode()).decode()
    instance_response = ec2.run_instances(
        ImageId=ami_id,
        MinCount=1,
        MaxCount=1,
        InstanceType='t3.micro',
        KeyName=key_name,
        SecurityGroupIds=[sg_id],
        UserData=encoded_user_data
    )
    instance_id = instance_response['Instances'][0]['InstanceId']
    print(f'EC2 instance created: {instance_id}')
    return instance_id

def get_vpc_and_subnets(ec2):
    """
    Get the default VPC and its subnet IDs.

    Args:
        ec2: boto3 EC2 client

    Returns:
        tuple: (VPC ID, list of subnet IDs)
    """
    vpc_response = ec2.describe_vpcs(Filters=[{'Name': 'isDefault', 'Values': ['true']}])
    vpc_id = vpc_response['Vpcs'][0]['VpcId']
    subnets_response = ec2.describe_subnets(Filters=[{'Name': 'vpc-id', 'Values': [vpc_id]}])
    subnets = [s['SubnetId'] for s in subnets_response['Subnets']]
    print('Default VPC found:', vpc_id)
    return vpc_id, subnets

def create_elb_security_group(ec2, vpc_id):
    """
    Create a security group for the Application Load Balancer.
    
    Args:
        ec2: boto3 EC2 client
        vpc_id (str): VPC ID
    
    Returns:
        str: Security group ID
    """
    elb_sg_response = ec2.create_security_group(
        GroupName='elb-security-group',
        Description='Security group for ELB',
        VpcId=vpc_id
    )
    elb_sg_id = elb_sg_response['GroupId']
    ec2.authorize_security_group_ingress(
        GroupId=elb_sg_id,
        IpPermissions=[
            {
                'IpProtocol': 'tcp',
                'FromPort': 80,
                'ToPort': 80,
                'IpRanges': [{'CidrIp': '0.0.0.0/0'}]
            }
        ]
    )
    return elb_sg_id

def create_alb(elb, subnets, elb_sg_id):
    """
    Create an Application Load Balancer.
    
    Args:
        elb: boto3 ELBv2 client
        subnets (list): List of subnet IDs
        elb_sg_id (str): Security group ID
    
    Returns:
        tuple: (ALB ARN, ALB DNS name)
    """
    alb_response = elb.create_load_balancer(
        Name='my-alb',
        Subnets=subnets[:2],
        SecurityGroups=[elb_sg_id],
        Scheme='internet-facing',
        Type='application'
    )
    alb_arn = alb_response['LoadBalancers'][0]['LoadBalancerArn']
    alb_dns = alb_response['LoadBalancers'][0]['DNSName']
    return alb_arn, alb_dns

def create_target_group(elb, vpc_id):
    """
    Create a target group for the ALB.
    
    Args:
        elb: boto3 ELBv2 client
        vpc_id (str): VPC ID
    
    Returns:
        str: Target group ARN
    """
    tg_response = elb.create_target_group(
        Name='my-target-group',
        Protocol='HTTP',
        Port=80,
        VpcId=vpc_id
    )
    return tg_response['TargetGroups'][0]['TargetGroupArn']

def register_targets(elb, tg_arn, instance_id):
    """
    Register EC2 instance as a target in the target group.
    
    Args:
        elb: boto3 ELBv2 client
        tg_arn (str): Target group ARN
        instance_id (str): EC2 instance ID
    """
    elb.register_targets(
        TargetGroupArn=tg_arn,
        Targets=[{'Id': instance_id}]
    )

def create_listener(elb, alb_arn, tg_arn):
    """
    Create a listener for the ALB that forwards traffic to the target group.
    
    Args:
        elb: boto3 ELBv2 client
        alb_arn (str): ALB ARN
        tg_arn (str): Target group ARN
    """
    elb.create_listener(
        LoadBalancerArn=alb_arn,
        Protocol='HTTP',
        Port=80,
        DefaultActions=[{
            'Type': 'forward',
            'TargetGroupArn': tg_arn
        }]
    )

def main():
    """
    Main function to orchestrate the AWS infrastructure setup.

    Orchestrates the creation of:
    1. EC2 key pair
    2. Security groups (EC2 and ALB)
    3. EC2 instance with web server
    4. Application Load Balancer
    5. Target group and listener configuration
    """
    my_ip = get_public_ip()

    # Create the EC2 environment.
    ec2 = boto3.client('ec2')
    key_name = create_key_pair(ec2)
    sg_id = create_security_group(ec2, my_ip)
    ami_id = get_ami_id(ec2)
    user_data_script = get_user_data_script()
    instance_id = create_instance(ec2, ami_id, sg_id, key_name, user_data_script)

    # Create the load balancer and connect the instance.
    elb = boto3.client('elbv2')
    vpc_id, subnets = get_vpc_and_subnets(ec2)
    elb_sg_id = create_elb_security_group(ec2, vpc_id)
    alb_arn, alb_dns = create_alb(elb, subnets, elb_sg_id)
    tg_arn = create_target_group(elb, vpc_id)
    register_targets(elb, tg_arn, instance_id)
    create_listener(elb, alb_arn, tg_arn)

    print('ALB created at:', alb_dns)

if __name__ == '__main__':
    main()