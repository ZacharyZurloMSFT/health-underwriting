targetScope = 'resourceGroup'

param location string = resourceGroup().location
param workload string = 'health-underwriting'
param modelName string = 'gpt-6-luna'
param modelVersion string = '2026-09-22'
param contentModelName string = 'gpt-5.2'
param contentModelVersion string = '2025-12-11'
param modelCapacity int = 10
param modelSku string = 'DataZoneStandard'

var storageName = 'st${replace(workload, '-', '')}${take(uniqueString(resourceGroup().id), 4)}'
var tags = { workload: workload, environment: 'synthetic-pilot' }
var scopeId = subscription().id

resource foundry 'Microsoft.CognitiveServices/accounts@2026-11-01' = {
  name: 'foundry-${workload}'
  location: location
  kind: 'AIServices'
  sku: { name: 'S0' }
  identity: { type: 'SystemAssigned' }
  tags: tags
  properties: {
    allowProjectManagement: true
    customSubDomainName: 'foundry-${workload}'
    disableLocalAuth: true
  }
}

resource project 'Microsoft.CognitiveServices/accounts/projects@2026-11-01' = {
  parent: foundry
  name: 'project-${workload}'
  location: location
  identity: { type: 'SystemAssigned' }
  properties: {
    displayName: 'Health Underwriting'
    description: 'InsureAI synthetic pilot using the new Microsoft Foundry.'
  }
  tags: tags
  // Foundry serializes model and project writes to the same account.
  dependsOn: [embedding]
}

resource inference 'Microsoft.CognitiveServices/accounts/deployments@2026-11-01' = {
  parent: foundry
  name: modelName
  sku: { name: modelSku, capacity: modelCapacity }
  properties: {
    model: { format: 'OpenAI', name: modelName, version: modelVersion }
    versionUpgradeOption: 'NoAutoUpgrade'
  }
}

resource content 'Microsoft.CognitiveServices/accounts/deployments@2026-11-01' = {
  parent: foundry
  name: contentModelName
  sku: { name: modelSku, capacity: modelCapacity }
  properties: {
    model: { format: 'OpenAI', name: contentModelName, version: contentModelVersion }
    versionUpgradeOption: 'NoAutoUpgrade'
  }
  dependsOn: [inference]
}

resource embedding 'Microsoft.CognitiveServices/accounts/deployments@2026-11-01' = {
  parent: foundry
  name: 'text-embedding-3-large'
  sku: { name: 'Standard', capacity: modelCapacity }
  properties: {
    model: { format: 'OpenAI', name: 'text-embedding-3-large', version: '1' }
    versionUpgradeOption: 'NoAutoUpgrade'
  }
  dependsOn: [content]
}

resource search 'Microsoft.Search/searchServices@2026-11-01' = {
  name: 'search-${workload}'
  location: location
  identity: { type: 'SystemAssigned' }
  sku: { name: 'serverless' }
  tags: tags
  properties: {
    disableLocalAuth: true
    semanticSearch: 'standard'
  }
}

resource storage 'Microsoft.Storage/storageAccounts@2025-06-01' = {
  name: storageName
  location: location
  kind: 'StorageV2'
  sku: { name: 'Standard_LRS' }
  tags: tags
  properties: {
    allowSharedKeyAccess: false
    allowBlobPublicAccess: false
    supportsHttpsTrafficOnly: true
    minimumTlsVersion: 'TLS1_2'
  }
}

resource blob 'Microsoft.Storage/storageAccounts/blobServices@2025-06-01' = {
  parent: storage
  name: 'default'
  properties: {}
}

resource policies 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' = {
  parent: blob
  name: 'synthetic-policies'
  properties: { publicAccess: 'None' }
}

resource cases 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' = {
  parent: blob
  name: 'applications'
  properties: { publicAccess: 'None' }
}

resource storageReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(policies.id, search.id, 'Storage Blob Data Reader')
  scope: policies
  properties: {
    principalId: search.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: '${scopeId}/providers/Microsoft.Authorization/roleDefinitions/2a2b9908-6ea1-4ae2-8e65-a410df84e7d1'
  }
}

resource searchEmbeddingUser 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(foundry.id, search.id, 'Cognitive Services OpenAI User')
  scope: foundry
  properties: {
    principalId: search.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: '${scopeId}/providers/Microsoft.Authorization/roleDefinitions/5e0bd9bd-7b93-4f28-af87-19fc36ad61bd'
  }
}

resource messaging 'Microsoft.ServiceBus/namespaces@2024-01-01' = {
  name: 'sb-${workload}'
  location: location
  sku: { name: 'Standard', tier: 'Standard' }
  tags: tags
  properties: { disableLocalAuth: true, minimumTlsVersion: '1.2' }
}

resource jobs 'Microsoft.ServiceBus/namespaces/queues@2024-01-01' = {
  parent: messaging
  name: 'document-jobs'
  properties: {
    requiresSession: true
    requiresDuplicateDetection: true
    duplicateDetectionHistoryTimeWindow: 'PT10M'
    lockDuration: 'PT1M'
    maxDeliveryCount: 5
    deadLetteringOnMessageExpiration: true
  }
}

output AZURE_AI_PROJECT_ID string = project.id
output AZURE_AI_PROJECT_ENDPOINT string = 'https://${foundry.name}.services.ai.azure.com/api/projects/${project.name}'
output AZURE_OPENAI_ENDPOINT string = 'https://${foundry.name}.openai.azure.com'
output AZURE_OPENAI_DEPLOYMENT_NAME string = inference.name
output AZURE_CONTENT_UNDERSTANDING_ENDPOINT string = 'https://${foundry.name}.services.ai.azure.com'
output AZURE_CONTENT_UNDERSTANDING_COMPLETION_DEPLOYMENT string = content.name
output AZURE_CONTENT_UNDERSTANDING_EMBEDDING_DEPLOYMENT string = embedding.name
output FOUNDRY_IQ_ENDPOINT string = 'https://${search.name}.search.windows.net'
output AZURE_STORAGE_ACCOUNT_NAME string = storage.name
output AZURE_STORAGE_ACCOUNT_ID string = storage.id
output AZURE_STORAGE_CONTAINER_NAME string = cases.name
output AZURE_SERVICEBUS_NAMESPACE string = '${messaging.name}.servicebus.windows.net'
