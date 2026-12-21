param(
    [Parameter(Mandatory=$true)][string]$Subscription,
    [Parameter(Mandatory=$true)][string]$ProjectEndpoint,
    [string]$ModelDeployment = 'gpt-6-luna'
)

$ErrorActionPreference = 'Stop'
if ($ProjectEndpoint -notmatch '^https://[a-z0-9-]+\.services\.ai\.azure\.com/api/projects/[a-zA-Z0-9-]+$') {
    throw 'Specify the new Foundry project endpoint.'
}
Add-Type -AssemblyName System.Net.Http
Add-Type -AssemblyName System.IO.Compression
$buffer = New-Object IO.MemoryStream
$archive = [IO.Compression.ZipArchive]::new($buffer, [IO.Compression.ZipArchiveMode]::Create, $true)
try {
    foreach ($file in @('main.py', 'requirements.txt')) {
        $entry = $archive.CreateEntry($file)
        $entry.LastWriteTime = [DateTimeOffset]::new(2026, 1, 1, 0, 0, 0, [TimeSpan]::Zero)
        $stream = $entry.Open()
        try {
            $bytes = [IO.File]::ReadAllBytes((Join-Path $PSScriptRoot "..\hosted\$file"))
            $stream.Write($bytes, 0, $bytes.Length)
        } finally { $stream.Dispose() }
    }
} finally { $archive.Dispose() }
$payload = $buffer.ToArray()
$buffer.Dispose()
$hash = [Security.Cryptography.SHA256]::Create()
try { $digest = ([BitConverter]::ToString($hash.ComputeHash($payload))).Replace('-', '').ToLowerInvariant() }
finally { $hash.Dispose() }

$token = az account get-access-token --subscription $Subscription --resource 'https://ai.azure.com' --query accessToken --output tsv --only-show-errors
if ($LASTEXITCODE -ne 0 -or -not $token) { throw 'Unable to obtain a Foundry access token.' }
$client = [Net.Http.HttpClient]::new()
$client.Timeout = [TimeSpan]::FromMinutes(2)
$client.DefaultRequestHeaders.Authorization = [Net.Http.Headers.AuthenticationHeaderValue]::new('Bearer', $token)
try {
    foreach ($agent in @(
        @{ name = 'evidence-health-underwriting'; operation = 'evidence' },
        @{ name = 'policy-assistant-health-underwriting'; operation = 'communication' }
    )) {
        $metadata = @{
            description = 'InsureAI synthetic review pilot; no authority to approve or send decisions.'
            definition = @{
                kind = 'hosted'
                protocol_versions = @(@{protocol='invocations'; version='2.0.0'})
                cpu = '0.5'
                memory = '1Gi'
                code_configuration = @{
                    runtime = 'python_3_13'
                    entry_point = @('python', 'main.py')
                    dependency_resolution = 'remote_build'
                }
                environment_variables = @{
                    AZURE_AI_MODEL_DEPLOYMENT_NAME = $ModelDeployment
                    FOUNDRY_PROJECT_ENDPOINT = $ProjectEndpoint
                    PYTHONNOUSERSITE = '1'
                    INSUREAI_AGENT_OPERATION = $agent.operation
                }
            }
        } | ConvertTo-Json -Depth 10 -Compress
        $uri = "$ProjectEndpoint/agents/$($agent.name)?api-version=v1"
        $existing = $client.GetAsync($uri).GetAwaiter().GetResult()
        $multipart = [Net.Http.MultipartFormDataContent]::new()
        $multipart.Add([Net.Http.StringContent]::new($metadata, [Text.Encoding]::UTF8, 'application/json'), 'metadata')
        $zip = [Net.Http.ByteArrayContent]::new($payload)
        $zip.Headers.ContentType = [Net.Http.Headers.MediaTypeHeaderValue]::new('application/zip')
        $multipart.Add($zip, 'code', "$($agent.name).zip")
        $request = [Net.Http.HttpRequestMessage]::new([Net.Http.HttpMethod]::Post, $uri)
        if ([int]$existing.StatusCode -eq 404) {
            $request.RequestUri = [Uri]"$ProjectEndpoint/agents?api-version=v1"
            $request.Headers.Add('x-ms-agent-name', $agent.name)
        } elseif (-not $existing.IsSuccessStatusCode) {
            throw "Unable to check agent $($agent.name): HTTP $([int]$existing.StatusCode)"
        }
        $request.Headers.Add('x-ms-code-zip-sha256', $digest)
        $request.Content = $multipart
        try {
            $response = $client.SendAsync($request).GetAwaiter().GetResult()
            $body = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult()
            if (-not $response.IsSuccessStatusCode) {
                throw "Deployment of $($agent.name) failed: HTTP $([int]$response.StatusCode) $body"
            }
            $version = $body | ConvertFrom-Json
            [pscustomobject]@{ name = $agent.name; version = $version.version; status = $version.status }
        } finally { $request.Dispose() }
    }
} finally { $client.Dispose() }
