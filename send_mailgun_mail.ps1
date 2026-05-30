function Send-Email {
    param (
        [Parameter(Mandatory)]
        [securestring]$mgApiKey,
        [Parameter(Mandatory)]
        [string]$subject,
        [Parameter(Mandatory)]
        [string]$body,
        [Parameter(Mandatory)]
        [string]$to,
        [string]$from = 'TechApps Alerts <techapps-noreply@aps.edu>',
        [string]$attachment,
        [switch]$html
    )

    # Create credentials, api is username and password is Mailgun API key
    $credentials = "api:"`
    + "$([System.Runtime.InteropServices.Marshal]::PtrToStringAuto(`
        [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($mgApiKey)))"

    # Encode credentials to base64
    $encodedCredentials = [Convert]::ToBase64String([System.Text.Encoding]::ASCII.GetBytes($credentials))

    # Create GUID to use as boundary for multipart form-data, and variable for linefeed
    $boundary = [System.Guid]::NewGuid().ToString(); 
    $lf = "`r`n";

    # Create requestBody formatted as multipart form-data
    $requestBody = ( 
        "--${boundary}",
        "Content-Disposition: form-data; name=`"from`"${lf}",
        "${from}${lf}",
        "--${boundary}",
        "Content-Disposition: form-data; name=`"to`"${lf}",
        "${to}${lf}",
        "--${boundary}",
        "Content-Disposition: form-data; name=`"subject`"${lf}",
        "${subject}${lf}",
        "--${boundary}",
        "Content-Disposition: form-data; name=`"$(if ($html) {'html'} else {'text'})`"${lf}",
        "${body}${lf}"
    )

    # Add attachment to form body if necessary
    if ($attachment) {
        # Read and encode attachment
        $fileBytes = [System.IO.File]::ReadAllBytes($attachment);
        $encodedFile = [System.Text.Encoding]::GetEncoding('ISO-8859-1').GetString($fileBytes);

        # Add encoded attachment to requestBody
        $requestBody += "--${boundary}"
        $requestBody += "Content-Disposition: form-data; name=`"attachment`"; filename=`"$((Get-Item -Path $attachment).Name)`""
        $requestBody += "Content-Type: application/octet-stream${lf}"
        $requestBody += $encodedFile
    }

    # Add closing boundary to requestBody and join strings using linefeed as delimeter
    $requestBody += "--${boundary}--${lf}"
    $requestBody = $requestBody -join $lf

    # Define parameters for Invoke-WebRequest
    $params = @{
        Uri = 'https://api.mailgun.net/v3/mg.aps.edu/messages'
        Body = $requestBody
        Method = 'Post'
        Headers = @{
            Authorization = "Basic ${encodedCredentials}"
            'Content-Type' = "multipart/form-data; boundary=`"${boundary}`""
        }
        UseBasicParsing = $true
    }

    # Invoke web request to Mailgun to send email, splat parameters
    $mailgunResponse = Invoke-WebRequest @params

    # Return response from Mailgun
    return $mailgunResponse
}


function New-HtmlEmailBody {
    param(
        [Parameter(Mandatory)]
        [string]$body,
        [Parameter()]
        [string]$cssStyles
    )

    # Add cssStyles and html skeleton to body
    $htmlBody = @"
    <!DOCTYPE html>
    <html>
        <head>
            <title>Email Body</title>
            <style>
                $(if ($cssStyles) {$cssStyles})
            </style>
        </head>
        <body>
            $body
        </body>
    </html>
"@

    # Return htmlBody
    return $htmlBody
}