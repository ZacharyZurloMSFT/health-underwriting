targetScope = 'resourceGroup'
param location string = resourceGroup().location
param workload string = 'health-underwriting'
param webImage string
param apiImage string
param entraClientId string
param tenantId string = tenant().tenantId
param publicIngress bool = false

var suffix = take(uniqueString(resourceGroup().id), 4)
var compact = replace(workload, '-', '')
var registryHost = 'acr${compact}${suffix}.azurecr.io'
var webName = 'app-${workload}'
var busNamespace = 'sb-${workload}'
var storage = 'st${compact}${suffix}'

resource uami 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' existing = { name: 'id-${workload}' }
resource env 'Microsoft.App/managedEnvironments@2026-01-01' existing = { name: 'cae-${workload}' }
resource insights 'Microsoft.Insights/components@2020-02-02' existing = { name: 'appi-${workload}' }

var origin = 'https://${webName}.${env.properties.defaultDomain}'
var processEnv = [
  { name: 'AZURE_CLIENT_ID', value: uami.properties.clientId }
  { name: 'AZURE_AI_PROJECT_ENDPOINT', value: 'https://foundry-${workload}.services.ai.azure.com/api/projects/project-${workload}' }
  { name: 'AZURE_OPENAI_ENDPOINT', value: 'https://foundry-${workload}.openai.azure.com' }
  { name: 'AZURE_OPENAI_DEPLOYMENT_NAME', value: 'gpt-6-luna' }
  { name: 'AZURE_OPENAI_USE_AZURE_AD', value: 'true' }
  { name: 'AZURE_CONTENT_UNDERSTANDING_ENDPOINT', value: 'https://foundry-${workload}.services.ai.azure.com' }
  { name: 'AZURE_CONTENT_UNDERSTANDING_USE_AZURE_AD', value: 'true' }
  { name: 'FOUNDRY_IQ_ENDPOINT', value: 'https://search-${workload}.search.windows.net' }
  { name: 'STORAGE_BACKEND', value: 'azure_blob' }
  { name: 'AZURE_STORAGE_ACCOUNT_NAME', value: storage }
  { name: 'AZURE_STORAGE_CONTAINER_NAME', value: 'applications' }
  { name: 'AZURE_SERVICEBUS_NAMESPACE', value: '${busNamespace}.servicebus.windows.net' }
  { name: 'AZURE_COSMOS_ENDPOINT', value: 'https://cosmos-${workload}.documents.azure.com:443/' }
  { name: 'AGENT_EXECUTION_ENABLED', value: 'true' }
  { name: 'USE_FOUNDRY_AGENTS', value: 'true' }
  { name: 'INSUREAI_LOCAL_DEMO', value: 'false' }
  { name: 'INSUREAI_TENANT_ID', value: tenantId }
  { name: 'INSUREAI_PUBLIC_ORIGIN', value: origin }
  { name: 'OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT', value: 'false' }
  { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: insights.properties.ConnectionString }
]

resource web 'Microsoft.App/containerApps@2026-01-01' = {
  name: webName
  location: location
  identity: { type: 'UserAssigned', userAssignedIdentities: { '${uami.id}': {} } }
  properties: {
    managedEnvironmentId: env.id
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: { external: publicIngress, allowInsecure: false, targetPort: 3000, transport: 'auto' }
      registries: [{ server: registryHost, identity: uami.id }]
      secrets: [{
        name: 'entra-client-secret'
        keyVaultUrl: 'https://kv${compact}${suffix}.vault.azure.net/secrets/entra-client-secret'
        identity: uami.id
      }]
    }
    template: {
      containers: [
        {
          name: 'web'
          image: '${registryHost}/${webImage}'
          resources: { cpu: json('0.25'), memory: '0.5Gi' }
          probes: [
            {
              type: 'Startup'
              httpGet: { path: '/readyz', port: 3000 }
              periodSeconds: 2
              timeoutSeconds: 2
              failureThreshold: 60
            }
            {
              type: 'Readiness'
              httpGet: { path: '/readyz', port: 3000 }
              periodSeconds: 2
              timeoutSeconds: 2
              failureThreshold: 1
            }
          ]
        }
        { name: 'api', image: '${registryHost}/${apiImage}', resources: { cpu: json('0.5'), memory: '1Gi' }, env: processEnv }
      ]
      scale: { minReplicas: 0, maxReplicas: 1 }
    }
  }
}

resource auth 'Microsoft.App/containerApps/authConfigs@2026-07-01' = {
  parent: web
  name: 'current'
  properties: {
    platform: { enabled: true }
    globalValidation: { unauthenticatedClientAction: 'RedirectToLoginPage', redirectToProvider: 'azureactivedirectory' }
    identityProviders: {
      azureActiveDirectory: {
        enabled: true
        registration: {
          clientId: entraClientId
          clientSecretSettingName: 'entra-client-secret'
          openIdIssuer: 'https://login.microsoftonline.com/${tenantId}/v2.0'
        }
        validation: { allowedAudiences: [entraClientId] }
      }
    }
    login: { tokenStore: { enabled: false } }
    httpSettings: { requireHttps: true }
  }
}

resource worker 'Microsoft.App/containerApps@2026-01-01' = {
  name: 'worker-${workload}'
  location: location
  identity: { type: 'UserAssigned', userAssignedIdentities: { '${uami.id}': {} } }
  properties: {
    managedEnvironmentId: env.id
    workloadProfileName: 'Consumption'
    configuration: { activeRevisionsMode: 'Single', registries: [{ server: registryHost, identity: uami.id }] }
    template: {
      containers: [{
        name: 'worker'
        image: '${registryHost}/${apiImage}'
        command: ['python', '-m', 'app.worker']
        resources: { cpu: json('0.5'), memory: '1Gi' }
        env: processEnv
      }]
      scale: {
        minReplicas: 0
        maxReplicas: 1
        rules: [{
          name: 'document-jobs'
          custom: {
            type: 'azure-servicebus'
            identity: uami.id
            metadata: { namespace: busNamespace, queueName: 'document-jobs', messageCount: '1' }
          }
        }]
      }
    }
  }
}

output appOrigin string = origin
