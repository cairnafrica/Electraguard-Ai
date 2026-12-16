// PostgreSQL 17 Flexible Server. With a subnet it sits in the private database subnet and has
// no public endpoint. Without one (no virtual network available) it gets a public endpoint
// that only Azure services may reach, with TLS and a password required. The administrator
// password arrives as a Key Vault reference from main.bicep.

param name string
param location string
@description('Delegated database subnet; empty for a public endpoint behind the firewall.')
param subnetId string = ''
param privateDnsZoneId string = ''
param sku string
param tier string
param storageGb int
param backupDays int

@secure()
param administratorPassword string

resource server 'Microsoft.DBforPostgreSQL/flexibleServers@2024-08-01' = {
  name: name
  location: location
  sku: { name: sku, tier: tier }
  properties: {
    version: '17'
    administratorLogin: 'electraguard_bootstrap'
    administratorLoginPassword: administratorPassword
    storage: { storageSizeGB: storageGb, autoGrow: 'Enabled' }
    backup: { backupRetentionDays: backupDays, geoRedundantBackup: 'Disabled' }
    highAvailability: { mode: 'Disabled' }
    network: empty(subnetId)
      ? { publicNetworkAccess: 'Enabled' }
      : {
          delegatedSubnetResourceId: subnetId
          privateDnsZoneArmResourceId: privateDnsZoneId
          publicNetworkAccess: 'Disabled'
        }
    authConfig: { activeDirectoryAuth: 'Disabled', passwordAuth: 'Enabled' }
  }
}

// 0.0.0.0 is Azure's rule for "services inside Azure", which includes our Container Apps.
// The rest of the internet is refused by the server firewall.
resource azureServices 'Microsoft.DBforPostgreSQL/flexibleServers/firewallRules@2024-08-01' = if (empty(subnetId)) {
  parent: server
  name: 'AllowAzureServices'
  properties: { startIpAddress: '0.0.0.0', endIpAddress: '0.0.0.0' }
}

resource database 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2024-08-01' = {
  parent: server
  name: 'electraguard'
  properties: { charset: 'UTF8', collation: 'en_US.utf8' }
}

output fqdn string = server.properties.fullyQualifiedDomainName
output databaseName string = database.name
