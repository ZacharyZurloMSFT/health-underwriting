targetScope = 'resourceGroup'
param location string = resourceGroup().location
param workload string = 'health-underwriting'
param tenantId string = tenant().tenantId
param bootstrapPrincipal string
param queueReceiverAssignmentName string = ''

var suffix = take(uniqueString(resourceGroup().id), 4)
var compact = replace(workload, '-', '')
var tags = { workload: workload, environment: 'synthetic-pilot' }
var scopeId = subscription().id

resource registry 'Microsoft.ContainerRegistry/registries@2025-04-01' = {
  name: 'acr${compact}${suffix}'
  location: location
  sku: { name: 'Basic' }
  properties: { adminUserEnabled: false }
  tags: tags
}

resource environment 'Microsoft.App/managedEnvironments@2026-01-01' = {
  name: 'cae-${workload}'
  location: location
  tags: tags
  properties: {
    workloadProfiles: [{ name: 'Consumption', workloadProfileType: 'Consumption' }]
    appLogsConfiguration: { destination: 'azure-monitor' }
    vnetConfiguration: { infrastructureSubnetId: infraSubnet.id }
  }
}

resource log 'Microsoft.OperationalInsights/workspaces@2025-02-01' = {
  name: 'log-${workload}'
  location: location
  tags: tags
  properties: { sku: { name: 'PerGB2018' }, retentionInDays: 30, workspaceCapping: { dailyQuotaGb: json('0.1') } }
}

resource insights 'Microsoft.Insights/components@2020-02-02' = {
  name: 'appi-${workload}'
  location: location
  kind: 'web'
  tags: tags
  properties: { Application_Type: 'web', WorkspaceResourceId: log.id }
}

resource cosmos 'Microsoft.DocumentDB/databaseAccounts@2025-04-15' = {
  name: 'cosmos-${workload}'
  location: location
  kind: 'GlobalDocumentDB'
  tags: tags
  properties: {
    databaseAccountOfferType: 'Standard'
    capabilities: [{ name: 'EnableServerless' }]
    consistencyPolicy: { defaultConsistencyLevel: 'Session' }
    locations: [{ locationName: location, failoverPriority: 0 }]
    disableLocalAuth: true
  }
}

resource casesDb 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases@2025-04-15' = {
  parent: cosmos
  name: 'underwriting-agents'
  properties: { resource: { id: 'underwriting-agents' } }
}

resource records 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-04-15' = [for name in [
  'underwriting_agent_runs'
  'token_tracking'
  'evaluations'
]: {
  parent: casesDb
  name: name
  properties: { resource: { id: name, partitionKey: { paths: ['/id'], kind: 'Hash' }, defaultTtl: 2592000 } }
}]

resource pilotState 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-04-15' = {
  parent: casesDb
  name: 'pilot_state'
  properties: { resource: { id: 'pilot_state', partitionKey: { paths: ['/bucket'], kind: 'Hash' }, defaultTtl: 2592000 } }
}

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-${workload}'
  location: location
  tags: tags
}

resource vault 'Microsoft.KeyVault/vaults@2024-11-01' = {
  name: 'kv${compact}${suffix}'
  location: location
  tags: tags
  properties: {
    tenantId: tenantId
    sku: { family: 'A', name: 'standard' }
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 14
  }
}

resource foundry 'Microsoft.CognitiveServices/accounts@2026-11-01' existing = { name: 'foundry-${workload}' }
resource project 'Microsoft.CognitiveServices/accounts/projects@2026-11-01' existing = {
  parent: foundry
  name: 'project-${workload}'
}
resource search 'Microsoft.Search/searchServices@2026-11-01' existing = { name: 'search-${workload}' }
resource storage 'Microsoft.Storage/storageAccounts@2025-06-01' existing = { name: 'st${compact}${suffix}' }
resource storageBlobs 'Microsoft.Storage/storageAccounts/blobServices@2025-06-01' existing = {
  parent: storage
  name: 'default'
}
resource applications 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' existing = {
  parent: storageBlobs
  name: 'applications'
}
resource messaging 'Microsoft.ServiceBus/namespaces@2024-01-01' existing = { name: 'sb-${workload}' }
resource queue 'Microsoft.ServiceBus/namespaces/queues@2024-01-01' existing = { parent: messaging, name: 'document-jobs' }

var roleBase = '${scopeId}/providers/Microsoft.Authorization/roleDefinitions/'
resource registryPull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: registry
  name: guid(registry.id, identity.id, 'pull')
  properties: { roleDefinitionId: '${roleBase}7f951dda-4ed3-4680-a7ca-43fe172d538d', principalId: identity.properties.principalId, principalType: 'ServicePrincipal' }
}
resource vaultApp 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: vault
  name: guid(vault.id, identity.id, 'secrets-user')
  properties: { roleDefinitionId: '${roleBase}4633458b-17de-408a-b874-0445c86b69e6', principalId: identity.properties.principalId, principalType: 'ServicePrincipal' }
}
resource vaultBootstrap 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: vault
  name: guid(vault.id, bootstrapPrincipal, 'secrets-officer')
  properties: { roleDefinitionId: '${roleBase}b86a8fe4-44ce-4948-aee5-eccb2c155cd7', principalId: bootstrapPrincipal, principalType: 'User' }
}
resource searchRead 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: search
  name: guid(search.id, identity.id, 'query')
  properties: { roleDefinitionId: '${roleBase}1407120a-92aa-4202-b7e9-c0e197c71c8f', principalId: identity.properties.principalId, principalType: 'ServicePrincipal' }
}
resource blobAccess 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: applications
  name: guid(applications.id, identity.id, 'case-access')
  properties: { roleDefinitionId: '${roleBase}ba92f5b4-2d11-453d-a403-e96b0029c9fe', principalId: identity.properties.principalId, principalType: 'ServicePrincipal' }
}
resource foundryAccess 'Microsoft.Authorization/roleAssignments@2022-04-01' = [for role in [
  '5e0bd9bd-7b93-4f28-af87-19fc36ad61bd'
  '59a2dba3-6303-4fd8-9a2e-8cbb4bdda972'
]: {
  scope: foundry
  name: guid(foundry.id, identity.id, role)
  properties: { roleDefinitionId: '${roleBase}${role}', principalId: identity.properties.principalId, principalType: 'ServicePrincipal' }
}]
resource agentInvoke 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: project
  name: guid(project.id, identity.id, 'foundry-user')
  properties: { roleDefinitionId: '${roleBase}53ca6127-db72-4b80-b1b0-d745d6d5456d', principalId: identity.properties.principalId, principalType: 'ServicePrincipal' }
}
resource queueRoles 'Microsoft.Authorization/roleAssignments@2022-04-01' = [for role in [
  '69a216fc-b8fb-44d8-bc22-1f3c2cd27a39'
  '4f6d3b9b-027b-4f4c-9142-0e5a2a2247e0'
]: {
  scope: queue
  name: role == '4f6d3b9b-027b-4f4c-9142-0e5a2a2247e0' && !empty(queueReceiverAssignmentName)
    ? queueReceiverAssignmentName
    : guid(queue.id, identity.id, role)
  properties: { roleDefinitionId: '${roleBase}${role}', principalId: identity.properties.principalId, principalType: 'ServicePrincipal' }
}]
resource cosmosRole 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2025-04-15' = {
  parent: cosmos
  name: guid(cosmos.id, identity.id, 'cosmos-data')
  properties: {
    principalId: identity.properties.principalId
    roleDefinitionId: '${cosmos.id}/sqlRoleDefinitions/00000000-0000-0000-0000-000000000002'
    scope: cosmos.id
  }
}

  resource network 'Microsoft.Network/virtualNetworks@2025-05-01' = {
    name: 'vnet-${workload}'
    location: location
    tags: tags
    properties: { addressSpace: { addressPrefixes: ['10.143.0.0/23'] } }
  }
  resource infraSubnet 'Microsoft.Network/virtualNetworks/subnets@2025-05-01' = {
    name: 'container-apps'
    parent: network
    properties: {
      addressPrefix: '10.143.0.0/24'
      delegations: [{ name: 'container-apps', properties: { serviceName: 'Microsoft.App/environments' } }]
    }
  }
  resource privateSubnet 'Microsoft.Network/virtualNetworks/subnets@2025-05-01' = {
    name: 'private-endpoints'
    parent: network
    properties: {
      addressPrefix: '10.143.1.0/26'
      privateEndpointNetworkPolicies: 'Disabled'
    }
    dependsOn: [infraSubnet]
  }
  var connections = [
    { name: 'blob', id: storage.id, group: 'blob', dns: 'privatelink.blob.core.windows.net' }
    { name: 'cosmos', id: cosmos.id, group: 'Sql', dns: 'privatelink.documents.azure.com' }
    { name: 'vault', id: vault.id, group: 'vault', dns: 'privatelink.vaultcore.azure.net' }
  ]
  resource endpoints 'Microsoft.Network/privateEndpoints@2025-05-01' = [for entry in connections: {
    name: 'pe-${entry.name}-${workload}'
    location: location
    tags: tags
    properties: {
      subnet: { id: privateSubnet.id }
      privateLinkServiceConnections: [{ name: entry.name, properties: { privateLinkServiceId: entry.id, groupIds: [entry.group] } }]
    }
  }]
  resource zones 'Microsoft.Network/privateDnsZones@2024-06-01' = [for entry in connections: {
    name: entry.dns
    location: 'global'
    tags: tags
  }]
  resource links 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2024-06-01' = [for (entry, i) in connections: {
    name: '${zones[i].name}/${workload}'
    location: 'global'
    properties: { virtualNetwork: { id: network.id }, registrationEnabled: false }
  }]
  resource groups 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2025-05-01' = [for (entry, i) in connections: {
    name: '${endpoints[i].name}/default'
    properties: { privateDnsZoneConfigs: [{ name: entry.name, properties: { privateDnsZoneId: zones[i].id } }] }
  }]
