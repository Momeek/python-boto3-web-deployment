import boto3
#create s3 bucket 
s3 = boto3.client('s3')

#Defining my buckets and its file
file_name = input("Enter your file name:")
bucket_name = "buckiti23232323"
object_name = file_name

try:
    s3.upload_file(file_name, bucket_name, object_name)
    print(f"File {file_name}, uploaded to {bucket_name} as {object_name}")

except Exception as e:
  print(f"An error occured: {e}")
