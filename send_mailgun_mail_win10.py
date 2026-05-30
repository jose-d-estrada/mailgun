import requests
import sys
import csv
import os
import datetime
import logging
from keeper_secrets_manager_core import SecretsManager
from keeper_secrets_manager_core.storage import FileKeyValueStorage


# Create Keeper secrets manager object and ignore config warning
os.environ['KSM_CONFIG_SKIP_MODE_WARNING'] = 'TRUE'
secrets_manager = SecretsManager(config=FileKeyValueStorage('config.json'))

# Define functions
def create_directory(parent_dir, dir):
    dir_path = os.path.join(parent_dir, dir)
    if not os.path.isdir(dir_path):
        print(f"Creating directory {dir_path}...")
        os.mkdir(dir_path)
    else:
        print(f"Directory {dir_path} already exists.")
    return dir_path


def setup_logger(log_dir_name, log_name):
    # Get current working directory and set logs directory
    cwd = os.getcwd()
    logs_dir = create_directory(parent_dir=cwd, dir=log_dir_name)

    # Get current date time and format it
    now = datetime.datetime.now()
    format_string = "%m-%d-%Y_%H-%M-%S-%f"
    formatted_now = now.strftime(format_string)

    # Create logger object and set level
    logger = logging.getLogger('logger')
    logger.setLevel(logging.DEBUG)

    # Set log message format
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')

    # Create a file handler to write logs to a file
    log_file_name = f"{log_name}-{formatted_now}.log"
    log_file = os.path.join(logs_dir, log_file_name)
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # Create a stream handler to print logs to the console
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG)  # You can set the desired log level for console output
    console_handler.setFormatter(formatter)

    # Add the handlers to the logger
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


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


def create_email_body(devices):
    formatted_devices = []

    for device in devices:
        serial_number = device["Serial Number"]
        asset_tag = device["APS Asset Tag"]
        model_name = device["Model"]
        host_name = device["Hostname"]

        formatted_devices.append(
            f"""
                <tr>
                    <td>{asset_tag}</td>
                    <td>{serial_number}</td>
                    <td>{model_name}</td>
                    <td>{host_name}</td>
                </tr>
            """
        )
    
    devices_string = "".join(formatted_devices)

    body = f"""
        <!DOCTYPE html>
        <html>
            <head>
                <style>
                    table, tr, td, th {{
                        text-align: left;
                        padding: 5px;
                        border: 1px solid black;
                        border-collapse: collapse;
                    }}
                </style>
            </head>
                <body>
                    <p>Hello APS Team Member,</p>
                    <p>You are receiving this email because you have recently logged into a Windows 10 device that needs to be upgraded to Windows 11. This upgrade is necessary for continued security and functionality as Microsoft has discontinued support for Windows 10.</p>
                    <p>The device needing to be upgraded to Windows 11 is listed below:</p>
                    <table>
                    <tr>
                        <th>APS Asset Tag</th>
                        <th>Serial Number</th>
                        <th>Model</th>
                        <th>Hostname</th>
                    </tr>
                    {devices_string}
                </table>
                    <p><b>The device will begin notifying you about the upgrade starting May 20, 2026, and will automatically begin the upgrade on Friday May 22, 2026 at 5:00pm.</b></p>
                    <p>The upgrade process may take several hours to complete, and your apps and settings will remain intact.</p>
                    <p>You will be able to postpone the upgrade until the May 22, 2026 at 5:00pm deadline by using the <b>Snooze and remind me option</b> in the upgrade notification window. You can also upgrade to Windows 11 prior to the deadline by following the steps below:</p>
                    <ol>
                        <li>If your device is a laptop, connect it to a charger.</li>
                        <li>Click the Start Menu and search for <b>Software Center</b>.</li>
                        <li>Click the Software Center to open it.</li>
                        <li>Click on <b>Operating Systems</b>.</li>
                        <li>Click on the <b>Windows 11 25H2 Upgrade</b> item and click <b>Install</b>.</li>
                        <li>Your device will begin the upgrade process and restart automatically to finish the upgrade.</li>
                    </ol>
                    <p>If you have any questions or experience any issues during the upgrade, please contact the APS Technology Service Desk at 505-830-8080 for assistance.</p>
                    <p>Thank you and have a great day,</p>
                </body>
        </html>
        """
    
    return body

# Start main script

# Setup logging
logger = setup_logger(log_dir_name="logs", log_name="win10_inplace_upgrade")

# Enable or disable test_mode
test_mode = False
logger.info(f"Test mode enabled?: {test_mode}")

# Get Mailgun api key from Keeper
logger.info("Importing Mailgun api key from Keeper...")
try:
    api_key = secrets_manager.get_secret_by_title('mg.aps.edu Domain Sending Key').field('API Key', single=True)
except:
    logger.error("Unable to import Mailgun api key. Exiting.")
    sys.exit(1)

# Create a dict of user data from CSV
users_csv = "win10_inplace_upgrade_5-20-26.csv"
users_dict = {}

logger.info(f"Importing users and their device data from CSV file {users_csv}...")
with open(users_csv, 'r') as file:
    reader = csv.DictReader(file)
    for row in reader:
        username = row["Last Logon User"]
        user_type = row["User Type"]
        user_email = row["User Email"]

        # Append device to user's dict if they already exist in main users_dict
        if username in users_dict:
            users_dict[username]["devices"].append(row)
        else:
            # Don't add students or users without email addresses to dict
            if (user_type == "Student") or (not(user_type)) or (not(user_email)):
                logger.info(f"User '{username}' is either a student or does not have an email address. Skipping user.")
                continue

            # Add new user to dict
            users_dict[username] = {
                "username": row["Last Logon User"],
                "display_name": row["User Display Name"],
                "user_type": row["User Type"],
                "email": row["User Email"],
                "devices": [row]
            }
users_count = len(users_dict.keys())
logger.info(f"Successfully imported {users_count} users.")

# Loop through users_dict and log data for each user
logger.info(f"Imported user and device data is below:")
for user, data in users_dict.items():
    logger.info("")
    logger.info(f"User details: {data["username"]}, {data["display_name"]}, {data["email"]}, {data["user_type"]}")
    device_count = len(data["devices"])
    logger.info(f"Devices ({device_count}):")
    for device in data["devices"]:
        serial_number = device["Serial Number"]
        asset_tag = device["APS Asset Tag"]
        model_name = device["Model"]
        logger.info(f"Serial {serial_number}, Asset Tag: {asset_tag}, Model: {model_name}")

# Get user confirmation before sending emails
logger.info("")
logger.info("Asking user for confirmation before sending emails.")
logger.info(f"WARNING: Email will be sent to {users_count} users. Test mode? {test_mode}")
confirmation = ask_for_confirmation(
    prompt="Do you want to proceed?"
)

# Exit if user did not confirm
if not confirmation:
    logger.info("User chose not to send emails. Exiting.")
    sys.exit(0)

logger.info("User provided confirmation. Emails will be sent.")

# Loop through each user in users_dict and send email with their device data
count = 0
for user, data in users_dict.items():
    email = ""
    # if test_mode:
    #     if count > 0:
    #         logger.info(f"Test mode enabled. Exiting after {count} iterations.")
    #         sys.exit(0)
    if count == 1:
        continue_confirmation = ask_for_confirmation(
            prompt="Check first email for correctness. Do you want to proceed?"
        )

        # Exit if user did not confirm
        if not continue_confirmation:
            logger.info("User chose not to continue sending emails. Exiting.")
            sys.exit(0)

    
    subject = f"Important: Upcoming Windows 11 Upgrade"
    
    devices = data["devices"]
    display_name = data["display_name"]
    email = data["email"]

    email_body = create_email_body(devices=devices)
    
    logger.info(f"Sending email to user {display_name} ({email}, {user})...")

    if test_mode:
        to = "jose.estrada@aps.edu"
    else:
        to = email

    response = send_email(
        api_key=api_key,
        to = to,
        subject = subject,
        body = email_body
    )

    logger.info(f"Response code: {response.status_code}")
    logger.info("")
    count = count + 1