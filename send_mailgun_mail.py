import requests
import json
import sys
import time
import csv
import os
from keeper_secrets_manager_core import SecretsManager
from keeper_secrets_manager_core.storage import FileKeyValueStorage


os.environ['KSM_CONFIG_SKIP_MODE_WARNING'] = 'TRUE'
secrets_manager = SecretsManager(config=FileKeyValueStorage('config.json'))


def send_email(
        api_key,
        to, 
        subject,
        body,
        sender = "APS Technology <no-reply@aps.edu>"
    ):

    url = "https://api.mailgun.net/v3/mg.aps.edu/messages"

    headers = {
        "Accept": "application/json"
    }

    data = {
        "from": sender,
        "to": to,
        "subject": subject,
        "html": body
    }

    response = requests.post(
        url=url,
        headers=headers,
        data=data,
        auth=("api", api_key)    
    )

    return response


def ask_for_confirmation(prompt):
    while True:
        response = input(f"{prompt} (y/n): ").lower()
        if response in ["y", "yes"]:
            return True
        elif response in ["n", "no"]:
            return False
        else:
            print("Please enter y or n.")


api_key = secrets_manager.get_secret_by_title('mg.aps.edu Domain Sending Key').field('API Key', single=True)

subject = "Test Apple Email"

body = """
<!DOCTYPE html>
<html>
    <head>
    </head>
    <body style="font-family: 'Trebuchet MS'; font-size: 14px;">
        <p>Hello,</p>

        <p>APS Technology must periodically replace aging hardware that no longer supports modern security or applications. This routine process supports the safety of our network, and reliability of devices.</p>

        <p>You are <b>actively logging in to an Apple device</b> which must be removed. The device you are logging in to can't upgrade to an operating system which can correctly install updates from Apple. </p>

        <p>The device ready for replacement with a new device is <b>APPLE DEVICE MODEL and ASSET TAG</b>. Please provide the requested information in the form linked below: </p>

        <a href="https://docs.google.com/forms/d/1Fj0F8GcRaArW2txhnLKq9UQD5s4d_ZU1daWC6kn49yQ/edit">Link to Form</a>

        <p>Please expect APS Technology to contact you again in the coming weeks to deliver the replacement device.</p>

        <p>Thank you so much for your assistance!</p>
    </body>
</html>
"""

# print("Email content:")
# print(body)

users_csv = "users.csv"

print("Importing users from CSV...")
users = []
with open(users_csv, 'r') as file:
    reader = csv.DictReader(file)
    for row in reader:
        display_name = row["DisplayName"]
        enabled = row["Enabled"]

        if enabled == "False":
            print(f"User {display_name} is disabled. Will not add to users list...")
            continue

        users.append(row)

print()
print("Email will be sent to the following users:")
for user in users:
    display_name = user["DisplayName"]
    email = user["Mail"]
    print(f"{display_name}, {email}")

print()
print(f"WARNING: Email will be sent to {len(users)} users.")
confirmation = ask_for_confirmation(
    prompt="Do you want to proceed?"
)

if not confirmation:
    print("User chose not to send emails. Exiting.")
    sys.exit(0)

for user in users:
    print()
    enabled = user["Enabled"]
    display_name = user["DisplayName"]
    email = user["Mail"]

    if enabled == "False":
        print(f"User {display_name} is disabled. Skipping...")
        continue

    print(f"Sending email to user {display_name} at email {email}...")
    response = send_email(
        api_key=api_key,
        to = email,
        subject = subject,
        body = body
    )

    print(response.content)