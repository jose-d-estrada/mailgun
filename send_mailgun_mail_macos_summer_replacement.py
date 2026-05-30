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
        sender = "APS Technology <it-device@aps.edu>"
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


def create_email_body():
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
                    <p>Hello,</p>

                    <p>You recently received an email from it-device@aps.edu, sent from APS Technology, regarding a Mac you’ve been using that has reached end-of-life status and now poses a security risk. We also received a Google Form submission from you asking for justification, and we are approving your specific request for a MacBook replacement.</p>
                    
                    <p>As summer approaches, most device replacements will take place between August and October. However, our summer team is available if you would like to complete your swap sooner.</p>

                    <p>If you’d like to arrange that, please send your preferred meeting location, a good contact number, and a time that you are available to it-tcs-leads@aps.edu so that a technician can schedule an appointment with you. Please bring the Mac listed in the original email, as we will need to collect it before issuing the new MacBook Air to you. Before your visit, please back up any important data. Our team will help ensure you have everything you need set up on your new device.</p>

                    <p>Thank you!</p>
                </body>
        </html>
        """
    
    return body

# Start main script

# Setup logging
logger = setup_logger(log_dir_name="logs", log_name="send_eol_su_comms")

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

# Import users from CSV
users_csv = "first_180_eol_mac_users.csv"
users = []

logger.info(f"Importing users CSV file {users_csv}...")
with open(users_csv, 'r') as file:
    reader = csv.DictReader(file)
    for row in reader:
        user_info = {
            "name": row["Name"],
            "email": row["Email Address"]
        }
        logger.info(f"Adding user {user_info["email"]} to users list...")
        users.append(user_info)
            
users_count = len(users)
logger.info(f"Successfully imported {users_count} users.")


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
for user in users:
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

    
    subject = f"Summer Replacement Option for Your Mac"
    
    display_name = user["name"]
    email = user["email"]

    email_body = create_email_body()
    
    logger.info(f"Sending email to user {display_name} ({email})...")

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