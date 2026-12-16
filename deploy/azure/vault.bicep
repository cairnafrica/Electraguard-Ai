// Key Vault and the apps' managed identity for ElectraGuard AI, deployed before everything
// else so secrets can be generated straight into the vault. deploy.sh grants the person
// deploying write access only for the length of an `infra` run and removes it afterwards.
//
// useRoleAssignments true (the default): the vault uses Azure RBAC, and access is granted with
// role assignments, which needs Owner or User Access Administrator on the resource group.
// false: the vault uses access policies instead, which plain Contributor can set. The identity
// can only read secrets; the deployer can write them until deploy.sh removes its policy.

param prefix string = 'electraguard'
param location string = resourceGroup().location

@description('Object id of whoever runs deploy.sh infra. Empty grants nothing.')
param deployerObjectId string = ''

@allowed(['User', 'ServicePrincipal'])
param deployerPrincipalType string = 'User'

@description('false when the deployer cannot create role assignments (Contributor only).')
param useRoleAssignments bool = true

var name = toLower(prefix)
var unique = uniqueString(resourceGroup().id, name)
var keyVaultSecretsOfficer = 'b86a8fe4-44ce-4948-aee5-eccb2c155cd7'

// The apps read their secrets and pull their images as this identity.
resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: '${name}-apps'
  location: location
}

var identityPolicy = {
  tenantId: subscription().tenantId
  objectId: identity.properties.principalId
  permissions: { secrets: ['get'] }
}
var deployerPolicy = {
  tenantId: subscription().tenantId
  objectId: deployerObjectId
  permissions: { secrets: ['get', 'list', 'set'] }
}

resource vault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: '${name}-${take(unique, 8)}'
  location: location
  properties: {
    tenantId: subscription().tenantId
    sku: { family: 'A', name: 'standard' }
    enableRbacAuthorization: useRoleAssignments
    accessPolicies: useRoleAssignments ? [] : (empty(deployerObjectId) ? [identityPolicy] : [identityPolicy, deployerPolicy])
    enableSoftDelete: true
    softDeleteRetentionInDays: 30
    enablePurgeProtection: true
    // Lets the PostgreSQL deployment read its administrator password with getSecret(),
    // so the password never passes through the deploy script.
    enabledForTemplateDeployment: true
  }
}

resource deployerWrite 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (useRoleAssignments && !empty(deployerObjectId)) {
  scope: vault
  name: guid(vault.id, deployerObjectId, keyVaultSecretsOfficer)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', keyVaultSecretsOfficer)
    principalId: deployerObjectId
    principalType: deployerPrincipalType
  }
}

output vaultName string = vault.name
output vaultId string = vault.id
output identityName string = identity.name
