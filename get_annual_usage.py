import datetime
import timedelta
import calendar
import email.utils
import requests
import csv
import json
import os
import sys
from keeper_secrets_manager_core import SecretsManager
from keeper_secrets_manager_core.storage import FileKeyValueStorage

os.environ['KSM_CONFIG_SKIP_MODE_WARNING'] = 'TRUE'
secrets_manager = SecretsManager(config=FileKeyValueStorage('config.json'))

def get_account_usage(api_key, start, end):
    url = "https://api.mailgun.net/v1/analytics/usage/metrics"

    headers = {
        "Content-Type": "application/json"
    }

    json = {
        "start": start,
        "end": end,
        "dimensions": [
            "subaccount"
        ],
        "metrics": [
            "processed_count"
        ],
        "include_aggregates": True
    }

    response = requests.post(
        url=url,
        headers=headers,
        json=json,
        auth=("api", api_key)    
    )

    return response

# # Get first day of current year in RFC 2822 format
# current_year = datetime.datetime.now().year
# first_day = datetime.datetime(current_year, 1, 1, tzinfo=datetime.timezone.utc)
# first_day_2822 = email.utils.format_datetime(first_day, usegmt=True)

# # Get first day of last year in RFC 2822 format
# last_year = current_year - 1
# first_day_last_year = datetime.datetime(last_year, 1, 1, tzinfo=datetime.timezone.utc)
# first_day_2822_last_year = email.utils.format_datetime(first_day_last_year, usegmt=True)

# print(f"First day of this year: {first_day_2822}")
# print(f"First day of last year: {first_day_2822_last_year}")

# # Get API key from Keeper
# api_key = secrets_manager.get_secret_by_title('Primary Account API Key').field('API Key', single=True)

# # Get usage data from Mailgun API
# response = get_account_usage(
#     api_key=api_key,
#     start=first_day_2822_last_year,
#     end=first_day_2822
# )

# if response.status_code != 200:
#     print(f"Error getting usage data. Error: {response.content}")
#     sys.exit(1)

# usage_details = response.json()
# print(json.dumps(usage_details, indent=4))

# processed_count = usage_details["aggregates"]["metrics"]["processed_count"]
# print(f"Processed count: {processed_count}")

results = []

# Get API key from Keeper
api_key = secrets_manager.get_secret_by_title('Primary Account API Key').field('API Key', single=True)

total_processed = 0

current_year = datetime.datetime.now().year
last_year = current_year - 1
first_day_last_year = datetime.datetime(last_year, 1, 1, tzinfo=datetime.timezone.utc)
first_day_2822_last_year = email.utils.format_datetime(first_day_last_year, usegmt=True)

for month in range(1,13):
    first_day = datetime.datetime(last_year, month, 1, tzinfo=datetime.timezone.utc)
    
    # if month < 12:
    #     next_month = month + 1
    #     year = last_year
    # else:
    #     next_month = 1
    #     year = last_year + 1

    time_delta = timedelta.Timedelta(seconds=1)

    # first_day_next_month = datetime.datetime(year, next_month, 1, tzinfo=datetime.timezone.utc)
    # first_day_next_month = first_day_next_month + time_delta
    first_day_2822 = email.utils.format_datetime(first_day, usegmt=True)
    # first_day_next_month_2822 = email.utils.format_datetime(first_day_next_month, usegmt=True)

    last_weekday_of_month, days_in_month = calendar.monthrange(last_year, month)
    last_day_of_month = datetime.datetime(last_year, month, days_in_month, tzinfo=datetime.timezone.utc)
    last_day_of_month = last_day_of_month.replace(hour=23, minute=59, second=59, microsecond=999999)
    last_day_of_month_2822 = email.utils.format_datetime(last_day_of_month, usegmt=True)

    print()
    print(first_day_2822)
    # print(first_day_next_month_2822)
    print(last_day_of_month_2822)

    # Get usage data from Mailgun API
    response = get_account_usage(
        api_key=api_key,
        start=first_day_2822,
        end=last_day_of_month_2822
    )

    if response.status_code != 200:
        print(f"Error getting usage data. Error: {response.content}")
        sys.exit(1)

    usage_details = response.json()
    print(json.dumps(usage_details, indent=4))

    processed_count = usage_details["aggregates"]["metrics"]["processed_count"]
    print(f"Processed count: {processed_count}")

    result = {
        "month": f"{month}/{last_year}",
        "processed_count": processed_count
    }

    results.append(result)

    total_processed = total_processed + int(processed_count)

print(f"TOTAL: {total_processed}")
results.append({
    "month": "TOTAL",
    "processed_count": total_processed
})

with open(f'mailgun_usage_2025.csv', 'w') as csv_file:
    fieldnames = [
        "month",
        "processed_count"
    ]
    
    writer = csv.DictWriter(csv_file, fieldnames=fieldnames, extrasaction='ignore')
    writer.writeheader()
    writer.writerows(results)


# # Get first day of current year in RFC 2822 format
# current_year = datetime.datetime.now().year
# first_day = datetime.datetime(current_year, 1, 1, tzinfo=datetime.timezone.utc)
# first_day_2822 = email.utils.format_datetime(first_day, usegmt=True)

# # Get first day of last year in RFC 2822 format
# last_year = current_year - 1
# first_day_last_year = datetime.datetime(last_year, 1, 1, tzinfo=datetime.timezone.utc)
# first_day_2822_last_year = email.utils.format_datetime(first_day_last_year, usegmt=True)

# print(f"First day of this year: {first_day_2822}")
# print(f"First day of last year: {first_day_2822_last_year}")

# # Get API key from Keeper
# api_key = secrets_manager.get_secret_by_title('Primary Account API Key').field('API Key', single=True)

# # Get usage data from Mailgun API
# response = get_account_usage(
#     api_key=api_key,
#     start=first_day_2822_last_year,
#     end=first_day_2822
# )

# if response.status_code != 200:
#     print(f"Error getting usage data. Error: {response.content}")
#     sys.exit(1)

# usage_details = response.json()
# # print(json.dumps(usage_details, indent=4))

# processed_count = usage_details["aggregates"]["metrics"]["processed_count"]
# print(f"Processed count for whole year: {processed_count}")