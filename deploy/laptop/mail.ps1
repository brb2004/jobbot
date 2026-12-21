#Requires -Version 7
$ErrorActionPreference = "Stop"
$ns = "jobbot"
$smtp = Read-Host "SMTP host (Enter for smtp.gmail.com)"
$imap = Read-Host "IMAP host (Enter for imap.gmail.com)"
$user = Read-Host "Mailbox login (the address you send from)"
$password = Read-Host "Mailbox app password" -MaskInput
$name = Read-Host "Your name as it should appear in the From line"
$address = Read-Host "Postal address for the footer (a PO box works; the law requires one)"
$values = @{
    SMTP_HOST = ($smtp ? $smtp : "smtp.gmail.com"); IMAP_HOST = ($imap ? $imap : "imap.gmail.com")
    MAIL_USER = $user; FROM_EMAIL = $user; MAIL_PASSWORD = $password; FROM_NAME = $name; POSTAL_ADDRESS = $address
}
kubectl -n $ns delete secret jobbot-mail --ignore-not-found | Out-Null
$secretArgs = foreach ($k in $values.Keys) { "--from-literal=$k=$($values[$k])" }
kubectl -n $ns create secret generic jobbot-mail @secretArgs | Out-Null
Remove-Variable password, values, secretArgs
Write-Host "saved jobbot-mail (never printed)"
