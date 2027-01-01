# HiFiBerry Configuration API Documentation

**Version 2.21.0**

- [Endpoints](#endpoints)
  - [Version Information](#version-information)
  - [System Information](#system-information)
  - [Configuration Management](#configuration-management)
  - [System Service Management](#system-service-management)
  - [SMB/CIFS Management](#smbcifs-management)
  - [Hostname Management](#hostname-management)
  - [Soundcard Management](#soundcard-management)
  - [System Management](#system-management)
  - [Network Configuration](#network-configuration)
  - [I2C Device Management](#i2c-device-management)
  - [Settings Management](#settings-management)
  - [Filesystem Management](#filesystem-management)
  - [Script Management](#script-management)
- [Configuration File](#configuration-file)
- [Examples](#examples)
- [Error Codes](#error-codes)

## Overview

The HiFiBerry Configuration API provides REST endpoints for managing configuration settings and system services in the HiFiBerry system. All responses are in JSON format with consistent structure.

> **Note:** Replace localhost with your actual server address. The default port is 1081.

## Endpoints

### Version Information

#### `GET /version`

Get version information and available endpoints.

**Response:**
```json
{
  "service": "hifiberry-config-api",
  "version": "2.21.0",
  "api_version": "v1",
  "description": "HiFiBerry Configuration Server",
  "endpoints": {
    "version": "/version",
    "systeminfo": "/api/v1/systeminfo",
    "keys": "/api/v1/keys",
    "audio_server": "/api/v1/audio-server",
    "key": "/api/v1/key/<key>",
    "systemd_services": "/api/v1/systemd/services",
    "systemd_service": "/api/v1/systemd/service/<service>",
    "systemd_service_exists": "/api/v1/systemd/service/<service>/exists",
    "systemd_operation": "/api/v1/systemd/service/<service>/<operation>",
    "smb_servers": "/api/v1/smb/servers",
    "smb_server_test": "/api/v1/smb/test/<server>",
    "smb_shares": "/api/v1/smb/shares/<server>",
    "smb_mounts": "/api/v1/smb/mounts",
    "smb_mount_config": "/api/v1/smb/mount",
    "smb_mount_all": "/api/v1/smb/mount-all",
    "hostname": "/api/v1/hostname",
    "soundcards": "/api/v1/soundcards",
    "soundcard_dtoverlay": "/api/v1/soundcard/dtoverlay",
    "soundcard_detect": "/api/v1/soundcard/detect",
    "system_reboot": "/api/v1/system/reboot",
    "system_shutdown": "/api/v1/system/shutdown",
    "filesystem_symlinks": "/api/v1/filesystem/symlinks",
    "scripts": "/api/v1/scripts",
    "script_info": "/api/v1/scripts/<script_id>",
    "script_execute": "/api/v1/scripts/<script_id>/execute",
    "network": "/api/v1/network",
    "i2c_devices": "/api/v1/i2c/devices",
    "settings_list": "/api/v1/settings",
    "settings_save": "/api/v1/settings/save",
    "settings_restore": "/api/v1/settings/restore"
  }
}
```

### System Information

#### `GET /api/v1/systeminfo`

Get system information including Pi model, HAT details, sound card information, system UUID, and hostname information.

**Response:**
```json
{
  "pi_model": {
    "name": "Raspberry Pi 4 Model B Rev 1.4",
    "version": "4",
    "memory": {
      "total_kb": 4010496,
      "total_mb": 3916,
      "total_gb": 4
    }
  },
  "hat_info": {
    "vendor": "HiFiBerry",
    "product": "DAC+ Pro",
    "uuid": "12345678-1234-1234-1234-123456789abc",
    "vendor_card": "HiFiBerry:DAC+ Pro"
  },
  "soundcard": {
    "name": "DAC+ Pro",
    "volume_control": "Digital",
    "headphone_volume_control": null,
    "hardware_index": 0,
    "output_channels": 2,
    "input_channels": 0,
    "features": ["usehwvolume"],
    "hat_name": "DAC+ Pro",
    "supports_dsp": false,
    "card_type": ["DAC"]
  },
  "system": {
    "uuid": "abcd1234-5678-90ef-1234-567890abcdef",
    "hostname": "hifiberry-player",
    "pretty_hostname": "HiFiBerry Music Player"
  },
  "status": "success"
}
```

**Response (Error):**
```json
{
  "pi_model": {
    "name": "unknown",
    "version": "unknown",
    "memory": {
      "total_kb": null,
      "total_mb": null,
      "total_gb": null
    }
  },
  "hat_info": {
    "vendor": null,
    "product": null,
    "uuid": null,
    "vendor_card": "unknown:unknown"
  },
  "soundcard": {
    "name": "unknown",
    "volume_control": null,
    "headphone_volume_control": null,
    "hardware_index": null,
    "output_channels": 0,
    "input_channels": 0,
    "features": [],
    "hat_name": null,
    "supports_dsp": false,
    "card_type": []
  },
  "system": {
    "uuid": null,
    "hostname": null,
    "pretty_hostname": null
  },
  "status": "error",
  "error": "Failed to collect system info"
}
```

### Configuration Management

#### `GET /api/v1/keys`

Get all configuration keys only (without values).

**Parameters:**
- **prefix** (query, optional): Filter keys by prefix

**Response:**
```json
{
  "status": "success",
  "data": ["volume", "soundcard"],
  "count": 2
}
```

#### `GET /api/v1/key/{key}`

Get a specific configuration value by key.

**Parameters:**
- **key** (path, required): Configuration key name
- **secure** (query, optional): Set to "true" for secure/encrypted values
- **default** (query, optional): Default value if key not found

**Response:**
```json
{
  "status": "success",
  "data": {
    "key": "volume",
    "value": "75"
  }
}
```

#### `POST` / `PUT /api/v1/key/{key}`

Set or update a configuration value.

**Parameters:**
- **key** (path, required): Configuration key name
- **Content-Type** (header, required): application/json

**Request Body:**
- **value** (required): The value to set
- **secure** (optional): Store as encrypted value

**Request Body Example:**
```json
{
  "value": "75",
  "secure": false
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Configuration key \"volume\" set successfully",
  "data": {
    "key": "volume",
    "value": "75"
  }
}
```

#### `DELETE /api/v1/key/{key}`

Delete a configuration key and its value.

**Parameters:**
- **key** (path, required): Configuration key name

**Response:**
```json
{
  "status": "success",
  "message": "Configuration key \"volume\" deleted successfully"
}
```

#### `POST /api/v1/config/reset`

Reset the system to factory defaults.

Clears the configuration database. Because they survive a reboot on their own,
the settings kept outside the database are reset as well:

- every service at the `all` permission level is enabled again, undoing players
  the user switched off (they start on the next boot);
- the PipeWire module settings - speaker EQ, volume limit, input processor - are
  set back to their defaults and their state file is removed, via
  `POST /api/v1/settings/reset` on pipewire-api.

- aas, where installed: its saved state is removed and PipeWire is chosen for
  the next boot (see `POST /api/v1/audio-server`).

All of these are best effort: a service that fails to enable, or a device
without pipewire-api, is reported in the response but does not fail the reset.
When aas was running or chosen, pipewire-api is not reachable and the PipeWire
settings cannot be reset right away; a marker file
(`/var/lib/hifiberry/pipewire-reset-pending`) is written and the next start of
config-server retries the reset every 5 seconds for up to 3 minutes.

**Response:**
```json
{
  "status": "success",
  "message": "Configuration database cleared",
  "data": {
    "services": {
      "status": "success",
      "enabled": ["librespot", "mpd", "raat", "shairport", "squeezelite"],
      "not_installed": [],
      "failed": {}
    },
    "pipewire": {
      "status": "success",
      "response": {
        "success": true,
        "message": "Reset 1 module(s) to defaults",
        "modules_reset": ["speakereq"],
        "settings_removed": true
      }
    },
    "audio_server": {
      "status": "success",
      "reboot_required": false
    }
  }
}
```

`audio_server.status` is `success`, `error` (with `message` and `errors`) or
`unavailable` (aas is not installed). `reboot_required` is `true` when aas was
running and the reset chose PipeWire, so the device must reboot to switch over.

### System Service Management

The systemd API allows controlled management of system services based on permissions defined in the configuration file.

#### `GET /api/v1/systemd/services`

List all configured services and their permissions.

**Response:**
```json
{
  "status": "success",
  "data": {
    "services": [
      {
        "service": "shairport",
        "permission_level": "all",
        "allowed_operations": ["start", "stop", "restart", "enable", "disable", "status"],
        "active": "active",
        "enabled": "enabled"
      },
      {
        "service": "mpd",
        "permission_level": "all",
        "allowed_operations": ["start", "stop", "restart", "enable", "disable", "status"],
        "active": "inactive",
        "enabled": "disabled"
      }
    ],
    "count": 2
  }
}
```

#### `GET /api/v1/systemd/service/{service}`

Get detailed status of a specific service.

**Parameters:**
- **service** (path, required): Service name

**Response:**
```json
{
  "status": "success",
  "data": {
    "service": "shairport",
    "active": "active",
    "enabled": "enabled",
    "status_output": "● shairport.service - Shairport Sync...",
    "status_returncode": 0,
    "allowed_operations": ["start", "stop", "restart", "enable", "disable", "status"]
  }
}
```

#### `GET /api/v1/systemd/service/{service}/exists`

Check if a systemd service exists on the system.

**Parameters:**
- **service** (path, required): Service name

**Response (Service Exists):**
```json
{
  "status": "success",
  "data": {
    "service": "shairport",
    "exists": true,
    "active": "active",
    "enabled": "enabled",
    "allowed_operations": ["start", "stop", "restart", "enable", "disable", "status"]
  }
}
```

**Response (Service Does Not Exist):**
```json
{
  "status": "success",
  "data": {
    "service": "nonexistent-service",
    "exists": false
  }
}
```

#### `POST /api/v1/systemd/service/{service}/{operation}`

Execute a systemd operation on a service.

**Parameters:**
- **service** (path, required): Service name
- **operation** (path, required): Operation to perform (start, stop, restart, enable, disable, status)

**Valid Operations:**
- `start` - Start the service
- `stop` - Stop the service
- `restart` - Restart the service
- `enable` - Enable the service for automatic startup
- `disable` - Disable the service from automatic startup
- `status` - Get service status (always allowed)

**Response (Success):**
```json
{
  "status": "success",
  "message": "Successfully executed start on shairport",
  "data": {
    "service": "shairport",
    "operation": "start",
    "output": "",
    "returncode": 0
  }
}
```

**Response (Permission Denied):**
```json
{
  "status": "error",
  "message": "Operation \"start\" not allowed for service \"restricted-service\". Allowed operations: [\"status\"]"
}
```

**Response (Service Not Found):**
```json
{
  "status": "error",
  "message": "Service \"nonexistent-service\" does not exist on the system"
}
```

### SMB/CIFS Management

The SMB/CIFS API provides functionality for discovering and mounting network shares containing music files. This enables accessing music libraries stored on NAS devices, Windows shares, or other SMB-compatible file servers.

**Version 2.0.0 Changes:**
- Unified mount/unmount operations into single `/api/v1/smb/mount` endpoint with action parameter
- Removed separate `/api/v1/smb/unmount` endpoint (BREAKING CHANGE)
- Added required `action` field to mount requests ("add" or "remove")
- Mount operations are now handled by the systemd service for better reliability
- Individual mount/unmount by ID endpoints have been removed
- New `/api/v1/smb/mount-all` endpoint triggers the sambamount systemd service
- Mount and unmount endpoints now only manage configurations, not active mounts

**Workflow:**
1. Use `/api/v1/smb/mount` with `"action": "add"` to create share configurations
2. Use `/api/v1/smb/mount-all` to restart sambamount service and mount all configured shares
3. Use `/api/v1/smb/mount` with `"action": "remove"` to remove configurations
4. Use `/api/v1/smb/mount-all` again to restart sambamount service - this will automatically unmount removed shares and mount remaining ones

**Smart Cleanup:**
- The system tracks which shares were previously mounted in `/tmp/sambamount_state.json`
- When `/api/v1/smb/mount-all` is called, it compares current configuration with previous state
- Shares that are no longer configured are automatically unmounted before mounting current shares
- State file is automatically cleaned up on system reboot for fresh startup

**Security Features:**
- Passwords are automatically encrypted using the secure configuration store
- All credentials are stored securely and never exposed in plain text
- Mount configurations persist across system reboots
- Support for various SMB protocol versions (SMB1, SMB2, SMB3)
- Systemd service runs with proper permissions for system-wide mount visibility

#### `GET /api/v1/smb/servers`

Discover SMB/CIFS file servers on the local network.

**Response:**
```json
{
  "status": "success",
  "data": {
    "servers": [
      {
        "ip": "192.168.1.100",
        "name": "MUSICSERVER",
        "hostname": "musicserver",
        "is_file_server": true,
        "services": ["File Server"],
        "local_network": "192.168.1.0/24",
        "interface": "eth0"
      },
      {
        "ip": "192.168.1.101",
        "name": "NAS",
        "hostname": "synology-nas",
        "is_file_server": true,
        "services": ["File Server"],
        "local_network": "192.168.1.0/24",
        "interface": "eth0"
      }
    ],
    "count": 2
  }
}
```

#### `POST /api/v1/smb/test/{server}`

Test connection to a specific SMB server.

**Parameters:**
- **server** (path, required): Server IP address or hostname

**Request Body:**
```json
{
  "server": "192.168.1.100",
  "username": "myuser",
  "password": "mypass"
}
```

**Request Body Parameters:**
- **server** (optional): Server IP address or hostname (overrides path parameter if provided)
- **username** (optional): Username for authentication
- **password** (optional): Password for authentication

**Response (Success - HTTP 200):**
```json
{
  "status": "success",
  "data": {
    "server": "192.168.1.100",
    "connected": true,
    "message": "Connection successful"
  }
}
```

**Response (Failure - HTTP 200):**
```json
{
  "status": "error",
  "message": "Connection failed",
  "data": {
    "server": "192.168.1.100",
    "connected": false,
    "error": "Authentication failed or server unreachable"
  }
}
```

#### `POST /api/v1/smb/shares`

List available shares on a specific SMB server.

**Request Body:**
```json
{
  "server": "192.168.1.100",
  "username": "test",
  "password": "password123",
  "detailed": true
}
```

**Parameters:**
- **server** (required): Server IP address or hostname
- **username** (optional): Username for authentication
- **password** (optional): Password for authentication
- **detailed** (optional): Set to true for detailed share information

**Response:**
```json
{
  "status": "success",
  "data": {
    "server": "192.168.1.100",
    "shares": [
      {
        "name": "music",
        "type": "Disk",
        "comment": "Music Library"
      },
      {
        "name": "media",
        "type": "Disk",
        "comment": "Media Files"
      },
      {
        "name": "backup",
        "type": "Disk",
        "comment": "Backup Storage"
      }
    ],
    "count": 3
  }
}
```

#### `GET /api/v1/smb/mounts`

List all configured SMB mount points for music access with real-time mount status.

**Response:**
```json
{
  "status": "success",
  "data": {
    "mounts": [
      {
        "id": 1,
        "server": "192.168.1.100",
        "share": "music",
        "mountpoint": "/data/music",
        "user": "musicuser",
        "version": "SMB3",
        "options": "rw,uid=1000,gid=1000",
        "mounted": true
      },
      {
        "id": 2,
        "server": "192.168.1.101",
        "share": "media",
        "mountpoint": "/data/nas-media",
        "user": "guest",
        "version": "SMB2",
        "options": "ro,uid=1000,gid=1000",
        "mounted": false
      }
    ],
    "count": 2,
    "summary": {
      "total": 2,
      "mounted": 1,
      "unmounted": 1
    }
  }
}
```

#### `POST /api/v1/smb/mount`

Create or remove SMB share configurations.

> **Note:** This endpoint only manages configurations. To mount all configured shares, use the `/api/v1/smb/mount-all` endpoint.

**Request Body:**
```json
{
  "action": "add",
  "server": "192.168.1.100",
  "share": "music",
  "mountpoint": "/data/music",
  "user": "musicuser",
  "password": "password123",
  "version": "SMB3",
  "options": "rw,uid=1000,gid=1000"
}
```

**Required Fields:**
- **action**: Action to perform ("add" to create configuration, "remove" to delete configuration)
- **server**: Server IP address or hostname
- **share**: Share name

**Optional Fields (for action "add"):**
- **mountpoint**: Mount point path (default: `/data/{server}-{share}`)
- **user**: Username for authentication
- **password**: Password for authentication (automatically encrypted and stored securely)
- **version**: SMB protocol version (SMB1, SMB2, SMB3)
- **options**: Additional mount options

> **Security Note:** Passwords are automatically encrypted using the secure configuration store and are never stored in plain text.

**Response (Add Success):**
```json
{
  "status": "success",
  "message": "SMB share configuration created successfully",
  "data": {
    "action": "add",
    "server": "192.168.1.100",
    "share": "music",
    "mountpoint": "/data/music",
    "note": "Configuration saved. Use /api/v1/smb/mount-all to mount all configured shares."
  }
}
```

**Response (Remove Success):**
```json
{
  "status": "success",
  "message": "SMB share configuration removed successfully",
  "data": {
    "action": "remove",
    "server": "192.168.1.100",
    "share": "music",
    "mountpoint": "/data/music",
    "note": "Configuration removed. Restart sambamount service to apply changes to active mounts."
  }
}
```

**Response (Missing Content-Type):**
- HTTP 400 Bad Request
```json
{
  "status": "error",
  "message": "Content-Type must be application/json"
}
```

**Response (Missing Request Body):**
- HTTP 400 Bad Request
```json
{
  "status": "error",
  "message": "Missing request body"
}
```

**Response (Missing Required Fields):**
- HTTP 400 Bad Request
```json
{
  "status": "error",
  "message": "Missing required fields: server and share"
}
```

**Response (Configuration Already Exists):**
- HTTP 400 Bad Request
```json
{
  "status": "error",
  "message": "Mount configuration already exists",
  "error": "configuration_exists",
  "details": "Mount configuration for 192.168.1.100/music already exists"
}
```

**Response (Configuration Save Failed):**
- HTTP 500 Internal Server Error
```json
{
  "status": "error",
  "message": "Failed to save mount configuration",
  "error": "configuration_save_failed",
  "details": "Failed to save mount configuration for 192.168.1.100/music"
}
```

**Response (Missing Action Field):**
- HTTP 400 Bad Request
```json
{
  "status": "error",
  "message": "Missing required field: action. Must be 'add' or 'remove'"
}
```

**Response (Invalid Action):**
- HTTP 400 Bad Request
```json
{
  "status": "error",
  "message": "Invalid action. Must be 'add' or 'remove'"
}
```

**Response (Missing Content-Type):**
- HTTP 400 Bad Request
```json
{
  "status": "error",
  "message": "Content-Type must be application/json"
}
```

**Response (Missing Request Body):**
- HTTP 400 Bad Request
```json
{
  "status": "error",
  "message": "Missing request body"
}
```

**Response (Missing Required Fields):**
- HTTP 400 Bad Request
```json
{
  "status": "error",
  "message": "Missing required fields: action, server and share"
}
```

**Response (Configuration Already Exists - for action "add"):**
- HTTP 400 Bad Request
```json
{
  "status": "error",
  "message": "Mount configuration already exists",
  "error": "configuration_exists",
  "details": "Mount configuration for 192.168.1.100/music already exists"
}
```

**Response (Configuration Not Found - for action "remove"):**
- HTTP 404 Not Found
```json
{
  "status": "error",
  "message": "Mount configuration not found for 192.168.1.100/music",
  "error": "Configuration not found",
  "details": "No mount configuration exists for server 192.168.1.100 and share music"
}
```

**Response (Configuration Save Failed):**
- HTTP 500 Internal Server Error
```json
{
  "status": "error",
  "message": "Failed to save mount configuration",
  "error": "configuration_save_failed",
  "details": "Failed to save mount configuration for 192.168.1.100/music"
}
```

**Response (Internal Server Error):**
- HTTP 500 Internal Server Error
```json
{
  "status": "error",
  "message": "Failed to process SMB share configuration",
  "error": "Permission denied",
  "details": "An internal server error occurred while processing the mount configuration"
}
```

#### `POST /api/v1/smb/mount-all`

Mount all configured Samba shares by restarting the sambamount systemd service.

> **Note:** This endpoint restarts the sambamount.service which will mount all configured SMB shares. Restarting ensures a fresh mount operation and applies any new configurations. The service runs with proper permissions to make mounts visible system-wide.
> 
> **Smart Cleanup:** The endpoint tracks previously mounted shares and automatically unmounts any shares that are no longer configured. This state is reset on system reboot to ensure clean startup.

**Request Body:** None required

**Response (Success):**
```json
{
  "status": "success",
  "message": "Samba mount service restarted successfully",
  "data": {
    "service": "sambamount.service",
    "action": "restarted",
    "configurations": [
      {
        "server": "192.168.1.100",
        "share": "music",
        "mountpoint": "/data/music",
        "id": 1
      },
      {
        "server": "192.168.1.27",
        "share": "data",
        "mountpoint": "/mnt/data",
        "id": 2
      }
    ],
    "count": 2,
    "cleanup": {
      "unmounted_shares": [
        {
          "mount_key": "192.168.1.100/old-share",
          "mountpoint": "/data/old-share",
          "status": "unmounted"
        }
      ],
      "count": 1
    },
    "note": "Check service logs with: journalctl -u sambamount.service -f"
  }
}
```

> **Note:** The `cleanup` section appears only when shares were automatically unmounted because they were removed from the configuration.

**Response (Service Restart Failed):**
- HTTP 500 Internal Server Error
```json
{
  "status": "error",
  "message": "Failed to restart Samba mount service",
  "error": "Service restart failed",
  "details": "Job for sambamount.service failed because the control process exited with error code",
  "data": {
    "service": "sambamount.service",
    "action": "restart_failed",
    "return_code": 1
  }
}
```

**Response (Service Restart Timeout):**
- HTTP 500 Internal Server Error
```json
{
  "status": "error",
  "message": "Timeout restarting Samba mount service",
  "error": "Service restart timeout",
  "details": "Timeout restarting sambamount.service after 30 seconds"
}
```

**Response (Internal Server Error):**
- HTTP 500 Internal Server Error
```json
{
  "status": "error",
  "message": "Failed to restart Samba mount service",
  "error": "Unexpected error occurred",
  "details": "An internal server error occurred while restarting the service"
}
```

## Audio Server

The device runs either PipeWire or aas. aas is only available where its package
is installed; otherwise only PipeWire exists.

### `GET /api/v1/audio-server`

**Response:**
```json
{
  "status": "success",
  "data": {
    "running": "pipewire",
    "chosen": "aas",
    "available": true
  }
}
```

- **running**: `aas` while `aas.service` is active, otherwise `pipewire`
- **chosen**: the server chosen for the next boot
- **available**: whether aas is installed

### `POST /api/v1/audio-server`

Choose the server for the next boot. Does not reboot.

**Request:**
```json
{ "server": "aas" }
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "running": "pipewire",
    "chosen": "aas",
    "available": true,
    "reboot_required": true,
    "warnings": []
  }
}
```

`warnings` lists the lines the switch command wrote to stderr while succeeding.

**Errors:** `400` when `server` is not `pipewire` or `aas`; `409` when aas is
not installed; `500` when the switch command fails or times out. After a
timeout the switch may be half done, so choose the server again.

## Bluetooth

hifiberry-bluetooth applies these settings to the adapter. They are kept in
its `bluetooth.conf`; a change takes effect within a second.

### `GET /api/v1/bluetooth/settings`

```json
{
  "status": "success",
  "data": {
    "capability": "NoInputNoOutput",
    "discoverable": false,
    "discoverableTimeout": 60,
    "pairable": true,
    "pairableTimeout": 0,
    "adapter": "AA:BB:CC:DD:EE:FF",
    "adapters": [
      {"address": "00:11:22:33:44:55", "name": "speaker", "bus": "built-in",
       "powered": false, "selected": false},
      {"address": "AA:BB:CC:DD:EE:FF", "name": "HiFiBerry-speaker", "bus": "usb",
       "powered": true, "selected": true}
    ]
  }
}
```

- `adapter`: the adapter chosen by its address, `""` for none. The chosen
  adapter is used and every other one is powered off. Without a choice, or
  while the chosen adapter is missing, the first adapter is used and the
  others are left alone.
- `adapters`: every adapter BlueZ has, `selected` marking the one in use;
  `bus` is `usb` or `built-in`. Empty without Bluetooth.

With an adapter chosen, `GET /api/v1/bluetooth/paired-devices` and the
system information list only that adapter's devices.

### `POST /api/v1/bluetooth/settings`

Query parameters, each optional: `capability`, `discoverable`,
`discoverable_timeout`, `pairable`, `pairable_timeout`, `adapter`.
`adapter` takes an address or an empty value; anything else is answered
with 400. The response is that of the `GET`.

## Hostname Management

### `GET /api/v1/hostname`

Get current system hostname and pretty hostname.

**Response:**
```json
{
  "status": "success",
  "data": {
    "hostname": "hifiberry",
    "pretty_hostname": "My HiFiBerry System"
  }
}
```

**Response Fields:**
- **hostname**: Current system hostname (DNS-compatible, lowercase, max 16 chars)
- **pretty_hostname**: Current pretty hostname (human-readable, can be null if not set)

### `POST /api/v1/hostname`

Set system hostname and/or pretty hostname.

**Request Body:**
```json
{
  "hostname": "new-hostname",
  "pretty_hostname": "My New HiFiBerry System"
}
```

**Request Parameters:**
- **hostname** (optional): System hostname to set (max 64 chars, ASCII letters/numbers/hyphens, no leading/trailing hyphens)
- **pretty_hostname** (optional): Pretty hostname to set (max 64 chars, printable ASCII characters)

**Notes:**
- You must provide at least one of `hostname` or `pretty_hostname`
- If only `pretty_hostname` is provided, the system hostname will be automatically derived from it
- The derived hostname will be sanitized (lowercase, spaces become hyphens, special chars removed)
- When setting a hostname, `/etc/hosts` is automatically updated to include the new hostname as 127.0.0.1
- Old hostname entries are removed from `/etc/hosts` when changing hostnames

**Example Request - Set both:**
```json
{
  "hostname": "music-server",
  "pretty_hostname": "Music Server"
}
```

**Example Request - Set only pretty hostname:**
```json
{
  "pretty_hostname": "My HiFiBerry Music System"
}
```

**Success Response:**
```json
{
  "status": "success",
  "message": "Hostname updated successfully",
  "data": {
    "hostname": "music-server",
    "pretty_hostname": "Music Server"
  }
}
```

**Error Responses:**

Invalid hostname format:
```json
{
  "status": "error",
  "message": "Invalid hostname format (max 64 chars, ASCII letters/numbers/hyphens, no leading/trailing hyphens)"
}
```

Invalid pretty hostname:
```json
{
  "status": "error",
  "message": "Invalid pretty hostname format"
}
```

Missing parameters:
```json
{
  "status": "error",
  "message": "Must provide either hostname or pretty_hostname"
}
```

## Soundcard Management

### `GET /api/v1/soundcards`

List all available HiFiBerry sound cards with their specifications and device tree overlay information.

**Response:**
```json
{
  "status": "success",
  "data": {
    "soundcards": [
      {
        "name": "DAC8x/ADC8x",
        "dtoverlay": "hifiberry-dac8x",
        "volume_control": null,
        "output_channels": 8,
        "input_channels": 8,
        "features": [],
        "supports_dsp": false,
        "card_type": ["DAC", "ADC"],
        "is_pro": false
      },
      {
        "name": "Digi2 Pro",
        "dtoverlay": "hifiberry-digi-pro",
        "volume_control": "Softvol",
        "output_channels": 2,
        "input_channels": 0,
        "features": ["dsp"],
        "supports_dsp": true,
        "card_type": ["Digi"],
        "is_pro": true
      }
    ],
    "count": 20
  }
}
```

**Response Fields:**
- **soundcards**: Array of sound card objects
- **count**: Total number of available sound cards

**Sound Card Object Fields:**
- **name**: Display name of the sound card
- **dtoverlay**: Device tree overlay required in config.txt
- **volume_control**: Volume control method (null if no hardware volume control)
- **headphone_volume_control**: Headphone volume control method (null if no headphone amplifier)
- **output_channels**: Number of output audio channels
- **input_channels**: Number of input audio channels
- **features**: Array of special features (e.g., "dsp", "toslink", "analoginput")
- **supports_dsp**: Boolean indicating if the card supports DSP processing
- **card_type**: Array of card types (e.g., "DAC", "ADC", "Amp", "Digi", "Headphone")
- **is_pro**: Boolean indicating if this is a professional-grade card

### `POST /api/v1/soundcard/dtoverlay`

Set the device tree overlay in config.txt for sound card configuration. This endpoint only accepts valid HiFiBerry sound card overlays.

**Request Body:**
```json
{
  "dtoverlay": "hifiberry-dac",
  "remove_existing": true
}
```

**Request Parameters:**
- **dtoverlay** (required): Device tree overlay name (must be from the supported HiFiBerry sound cards list)
- **remove_existing** (optional): Remove existing HiFiBerry overlays before setting new one (default: true)

**Success Response:**
```json
{
  "status": "success",
  "message": "Successfully set dtoverlay to 'hifiberry-dac' (removed existing HiFiBerry overlays)",
  "data": {
    "dtoverlay": "hifiberry-dac",
    "changes_made": true,
    "reboot_required": true
  }
}
```

**Success Response (No Changes):**
```json
{
  "status": "success",
  "message": "dtoverlay 'hifiberry-dac' was already configured",
  "data": {
    "dtoverlay": "hifiberry-dac",
    "changes_made": false,
    "reboot_required": false
  }
}
```

**Response Fields:**
- **dtoverlay**: The overlay that was set
- **changes_made**: Boolean indicating if config.txt was modified
- **reboot_required**: Boolean indicating if a system reboot is needed

**Error Responses:**

Missing dtoverlay parameter:
```json
{
  "status": "error",
  "message": "dtoverlay parameter is required"
}
```

Invalid dtoverlay:
```json
{
  "status": "error",
  "message": "Invalid dtoverlay 'invalid-overlay'. Must be one of the supported HiFiBerry overlays.",
  "valid_overlays": [
    "hifiberry-amp",
    "hifiberry-amp100,automute",
    "hifiberry-amp3",
    "hifiberry-amp4pro",
    "hifiberry-dac",
    "hifiberry-dac8x",
    "hifiberry-dacplus-std",
    "hifiberry-dacplushd",
    "hifiberry-dacplusadc",
    "hifiberry-dacplusadcpro",
    "hifiberry-dacplusdsp",
    "hifiberry-digi",
    "hifiberry-digi-pro"
  ]
}
```

Permission error:
```json
{
  "status": "error",
  "message": "Failed to set dtoverlay",
  "error": "Permission denied: /boot/firmware/config.txt"
}
```

**Notes:**
- This endpoint validates that the requested dtoverlay is from a supported HiFiBerry sound card
- The list of valid overlays can be retrieved from the `/api/v1/soundcards` endpoint
- Changes to config.txt require a system reboot to take effect
- The API automatically creates a backup of config.txt before making changes
- If `remove_existing` is true (default), existing HiFiBerry overlays will be removed first

### `GET /api/v1/soundcard/detect`

Detect the currently connected sound card and return its name and corresponding device tree overlay.

**Response:**

Sound card detected:
```json
{
  "status": "success",
  "message": "Sound card detected successfully",
  "data": {
    "card_name": "DAC2 Pro",
    "dtoverlay": "hifiberry-dacplus-pro",
    "volume_control": "Digital",
    "headphone_volume_control": "Headphone",
    "hardware_index": 0,
    "output_channels": 2,
    "input_channels": 0,
    "features": [],
    "hat_name": "DAC2 Pro",
    "supports_dsp": true,
    "card_type": ["DAC", "Headphone"],
    "card_detected": true,
    "definition_found": true
  }
}
```

No sound card detected:
```json
{
  "status": "success",
  "message": "No sound card detected",
  "data": {
    "card_name": null,
    "dtoverlay": null,
    "card_detected": false,
    "definition_found": false
  }
}
```

Error response:
```json
{
  "status": "error",
  "message": "Failed to detect sound card",
  "error": "Hardware detection failed"
}
```

**Response Data Fields:**
- **card_name**: Name of the detected sound card (or null if none detected)
- **dtoverlay**: Required device tree overlay for the detected card (or null if none detected)
- **volume_control**: Volume control method (or null if no hardware volume control)
- **headphone_volume_control**: Headphone volume control method (or null if no headphone amplifier)
- **hardware_index**: ALSA hardware index of the detected card
- **output_channels**: Number of output audio channels
- **input_channels**: Number of input audio channels
- **features**: Array of special features (e.g., "dsp", "toslink", "analoginput")
- **hat_name**: HAT name from EEPROM (or null if unavailable)
- **supports_dsp**: Boolean indicating if the card supports DSP processing
- **card_type**: Array of card types (e.g., "DAC", "ADC", "Amp", "Digi", "Headphone")
- **card_detected**: Boolean indicating if a sound card was detected
- **definition_found**: Boolean indicating if the detected card is in the known definitions

**Notes:**
- This endpoint attempts to detect sound cards using multiple methods (HAT EEPROM, aplay -l, etc.)
- If no sound card is detected, card_name and dtoverlay will be null
- The detection works with both HiFiBerry HATs with EEPROM and cards without EEPROM
- Use the returned dtoverlay value with the `/api/v1/soundcard/dtoverlay` endpoint to configure the system

## System Management

### `POST /api/v1/system/reboot`

Reboot the system after an optional delay. This endpoint provides a safe way to restart the system remotely.

**Request Body (Optional):**
```json
{
  "delay": 10
}
```

**Request Parameters:**
- **delay** (optional): Number of seconds to wait before rebooting (0-300 seconds, default: 5)

**Success Response:**
```json
{
  "status": "success",
  "message": "System reboot scheduled in 5 seconds",
  "data": {
    "delay": 5,
    "scheduled": true
  }
}
```

**Error Responses:**

Invalid delay value:
```json
{
  "status": "error",
  "message": "Delay must be between 0 and 300 seconds"
}
```

Invalid delay format:
```json
{
  "status": "error",
  "message": "Delay must be a valid integer"
}
```

Server error:
```json
{
  "status": "error",
  "message": "Failed to schedule system reboot",
  "error": "Permission denied"
}
```

### `POST /api/v1/system/shutdown`

Shutdown the system after an optional delay. This endpoint provides a safe way to power off the system remotely.

**Request Body (Optional):**
```json
{
  "delay": 10
}
```

**Request Parameters:**
- **delay** (optional): Number of seconds to wait before shutting down (0-300 seconds, default: 5)

**Success Response:**
```json
{
  "status": "success",
  "message": "System shutdown scheduled in 5 seconds",
  "data": {
    "delay": 5,
    "scheduled": true
  }
}
```

**Error Responses:**

Invalid delay value:
```json
{
  "status": "error",
  "message": "Delay must be between 0 and 300 seconds"
}
```

Invalid delay format:
```json
{
  "status": "error",
  "message": "Delay must be a valid integer"
}
```

Server error:
```json
{
  "status": "error",
  "message": "Failed to schedule system shutdown",
  "error": "Permission denied"
}
```

**Notes:**
- Both endpoints execute the operation in a background thread to allow the API response to be sent before the system shuts down
- The delay parameter allows time for the API response to be delivered and any cleanup operations to complete
- Operations require sudo privileges and will fail if the API server doesn't have the necessary permissions
- The system will log the operation before executing it
- Maximum delay is 5 minutes (300 seconds) for safety

### `GET /api/v1/system/overlay`

Whether the system runs with the RAM overlay, which keeps the system partition
read-only. Only the fast-boot image has it.

**Response:**
```json
{
  "status": "success",
  "data": {
    "available": true,
    "active": true,
    "enabled": false,
    "maintenance": false,
    "restart_required": true,
    "warnings": []
  }
}
```

- **available**: Whether this device can use it. If not, `unavailable_reason` says why.
- **active**: In use since the last start
- **enabled**: To be used from the next start on
- **maintenance**: Switched off for now, to install something
- **problem** (only if there was one): What went wrong at the last start
- **warnings**: Folders in use whose content would be lost at every restart

### `POST /api/v1/system/overlay`

Switch the RAM overlay on or off. The change takes effect at the next restart,
which this call does not trigger. The answer is the same as for `GET`.

**Request Body:**
```json
{
  "enabled": true
}
```

#### Extensions while the overlay is on

Installing or removing an extension then restarts the device twice, as the
change would be lost otherwise. `POST /api/v1/extensions/<package>/install` and
`.../uninstall` answer `409` with `"code": "restart_required"` until they are
called with `{"allow_restart": true}`. The job keeps its id across the restarts;
its phase is `restarting` until the work starts. The API does not answer while
the device restarts.

## Memory Usage

### `GET /api/v1/memory`

Reports memory usage grouped by feature, so an owner can see which features
are worth turning off. Read-only.

**Query parameters:**

| Parameter | Values | Meaning |
|---|---|---|
| `processes` | `1`, `true`, `yes` | Include a per-PID breakdown in each feature's `process_list`. Omitted by default. |

**Why not RES.** RSS counts every shared page in full, once per process using
it. Several Python services sharing an interpreter each report the interpreter's
pages as their own, so summing RES across features yields far more than the
machine has, and overstates what stopping any one of them returns. `pss_kb`
divides each shared page among its users and therefore sums correctly.

**Why `reclaimable` is a range.** No exact figure exists. Pages shared between a
feature's own processes are not counted in `min_kb`, and pages it shares with
the rest of the system will not be freed by stopping it. `min_kb` (private) is
the floor; `estimate_kb` (PSS) is the working estimate. Both are RAM-only.

**Why swap is reported separately, not added in.** `reclaimable` also carries
`swap_pss_kb`, the feature's PSS-weighted share of swap — but it is not folded
into `min_kb` or `estimate_kb`. Stopping a feature does return both its RAM and
its swap, but they are different resources: swap is disk, already reclaimed
from RAM, and freeing it does nothing for memory pressure. A feature can hold
little RAM and a lot of swap — on one device the local display held 56 MB of
RAM and 141 MB of swap — and a figure that adds them together reports 197 MB
"freed" when only 56 MB of RAM actually is, which misleads an owner watching
memory pressure and skews any ranking built on it. `swap_pss_kb` lets a caller
see the swap figure without that distortion.

**Dispositions.** `required` features are shown but offer no action — they
cannot be turned off without breaking playback. `disable` is `systemctl
disable`; `uninstall` goes through the extensions page; `reconfigure` means the
feature is turned off somewhere other than systemd. `none` means reported, no
action offered: the kernel, system and user-session buckets, and every unit
found on the device that no descriptor claims — most of those are core
plumbing (`dbus`, `systemd-journald`, `systemd-udevd`, `polkit`, `ssh`), and
suggesting they be reduced would be worse than suggesting nothing.

A feature descriptor in `features.d` may carry an optional `audio_server` field
(`"pipewire"` or `"aas"`); it is then listed only while that server is the
chosen one.

Only features with running processes appear. An installed but stopped extension
uses no memory and is not listed.

**Response:**

```json
{
  "system": {
    "total_kb": 2027104,
    "free_kb": 400000,
    "available_kb": 812340,
    "used_kb": 1214764,
    "cached_kb": 210400,
    "buffers_kb": 18200,
    "swap_total_kb": 102396,
    "swap_used_kb": 4096,
    "process_pss_kb": 900000,
    "unaccounted_kb": 12000
  },
  "features": [
    {
      "id": "mpd",
      "name": "Music Player Daemon",
      "category": "player",
      "icon": "music",
      "package": "hifiberry-mpd",
      "units": ["mpd.service"],
      "state": "active",
      "processes": 1,
      "disposition": "disable",
      "partial": false,
      "memory": {
        "rss_kb": 123702,
        "pss_kb": 118400,
        "private_kb": 114900,
        "shared_kb": 8802,
        "swap_kb": 2048,
        "swap_pss_kb": 1800,
        "reclaimable": { "min_kb": 114900, "estimate_kb": 118400, "swap_pss_kb": 1800 }
      }
    }
  ]
}
```

`unaccounted_kb` is `total_kb - process_pss_kb - cached_kb - buffers_kb -
free_kb`, reported so the rows visibly reconcile with the machine's RAM. Shared
memory is counted both in `cached_kb` and in process PSS, so it is clamped at
zero rather than going negative.

**Errors:** `503` with `{"status": "error", "message": "failed to collect memory
report"}` when `/proc` cannot be read. The response carries a generic
message; the underlying exception is logged server-side rather than returned,
so a collection failure does not hand a caller internal filesystem paths.

## Network Configuration

### `GET /api/v1/network`

Get network configuration including general network information and details for each physical network interface (ethernet and wireless).

**Response:**
```json
{
  "status": "success",
  "data": {
    "hostname": "hifiberry-system",
    "default_gateway": "192.168.1.1",
    "dns_servers": ["8.8.8.8", "8.8.4.4"],
    "interfaces": [
      {
        "name": "eth0",
        "mac": "b8:27:eb:12:34:56",
        "ipv4": "192.168.1.100",
        "netmask": "255.255.255.0",
        "state": "up",
        "type": "wired"
      },
      {
        "name": "wlan0",
        "mac": "b8:27:eb:ab:cd:ef",
        "ipv4": null,
        "netmask": null,
        "state": "down",
        "type": "wireless"
      }
    ]
  }
}
```

**Error Response:**
```json
{
  "status": "error",
  "message": "Failed to retrieve network configuration",
  "error": "Permission denied accessing network interfaces"
}
```

**Response Fields:**
- **status**: "success" for successful requests, "error" for failed requests
- **data**: Network configuration data (only present on success)
- **hostname**: System hostname
- **default_gateway**: Default gateway IP address (null if not available)
- **dns_servers**: Array of DNS server IP addresses
- **interfaces**: Array of physical network interface objects

**Interface Object Fields:**
- **name**: Interface name (e.g., eth0, wlan0)
- **mac**: MAC address of the interface
- **ipv4**: IPv4 address (null if not assigned)
- **netmask**: Network mask (null if not assigned)
- **state**: Interface state ("up", "down", "unknown")
- **type**: Interface type ("wired" or "wireless")

**Notes:**
- Only physical network interfaces are included (filters out virtual, Docker, and loopback interfaces)
- Interfaces starting with "eth" or "wlan" are automatically detected as physical interfaces
- DNS servers are read from `/etc/resolv.conf`
- Default gateway information is obtained from the system routing table

## I2C Device Management

### `GET /api/v1/i2c/devices`

Scan I2C bus for connected devices and detect kernel-used addresses.

**Parameters:**
- **bus** (query, optional): I2C bus number to scan (default: 1, range: 0-10)

**Response (Success):**
```json
{
  "status": "success",
  "data": {
    "bus_number": 1,
    "bus_path": "/dev/i2c-1",
    "bus_exists": true,
    "smbus2_available": true,
    "detected_devices": ["0x48", "0x60"],
    "kernel_used": ["0x60"],
    "scan_range": "0x03-0x77"
  }
}
```

**Response (I2C Bus Not Found):**
```json
{
  "status": "error",
  "data": {
    "bus_number": 1,
    "bus_path": "/dev/i2c-1",
    "bus_exists": false,
    "smbus2_available": true,
    "error": "I2C bus 1 not found. Make sure I2C is enabled."
  }
}
```

**Response (smbus2 Not Available):**
```json
{
  "status": "error",
  "data": {
    "bus_number": 1,
    "bus_path": "/dev/i2c-1",
    "bus_exists": true,
    "smbus2_available": false,
    "error": "smbus2 module not available. Cannot scan I2C bus."
  }
}
```

**Response Fields:**
- **bus_number**: I2C bus number that was scanned
- **bus_path**: Path to the I2C device file
- **bus_exists**: Boolean indicating if the I2C bus device exists
- **smbus2_available**: Boolean indicating if the smbus2 Python module is available
- **detected_devices**: Array of I2C addresses where devices responded (hex format)
- **kernel_used**: Array of I2C addresses already in use by kernel drivers (hex format)
- **scan_range**: Address range that was scanned
- **error**: Error message if scan failed

**Notes:**
- Requires I2C to be enabled in the system (dtparam=i2c_arm=on in config.txt)
- Requires smbus2 Python module to be installed
- Scans standard I2C address range (0x03-0x77)
- Detected devices are addresses that responded to read attempts
- Kernel-used addresses are detected from /sys/bus/i2c/devices/
- Similar functionality to `i2cdetect -y <bus>` command but using Python I2C library

## Player Registry

External players (third-party or community packages) register themselves by
dropping a descriptor into `/etc/hifiberry/players.d/`. These endpoints expose
that registry to the web interface.

This section describes the **HTTP surface** — what a client sends and receives.
For how to author a descriptor, where the files go and what the settings fields
mean when you write them, see `docs/add-your-own-player.md` in the
`hifiberry-os` repository.

Descriptors are re-read on every request, so a newly installed package appears
without restarting config-server. Malformed descriptors are skipped with a
warning rather than failing the request.

### `GET /api/v1/players`

List registered external players.

**Response:**
```json
{
  "status": "success",
  "data": {
    "players": [
      {
        "name": "AES67",
        "provided_by": "hifiberry-aes67",
        "systemd_service": "aes67",
        "icon_url": "/api/v1/players/icon/aes67",
        "allow_change": true,
        "maintainer_name": "HiFiBerry",
        "maintainer_url": "https://www.hifiberry.com/",
        "settings": [
          {
            "key": "latency",
            "type": "number",
            "label": "Latency (ms)",
            "description": "Receive buffer.",
            "default": 20,
            "value": 10,
            "min": 3,
            "max": 30,
            "step": 1,
            "widget": "slider"
          }
        ]
      }
    ]
  }
}
```

**Response Fields:**
- **name**: Display name
- **provided_by**: Package or project providing the player
- **systemd_service**: Service the web interface starts and stops, and the key used by the settings endpoint below
- **icon_url**: Path to the player's icon
- **allow_change**: Whether the enable/disable toggle is offered
- **maintainer_name** / **maintainer_url**: Optional attribution
- **settings**: Declared settings, each enriched with its current value. Empty array when the descriptor declares none.

**Settings entry fields:**
- **key**, **type**, **label**, **default**: as declared in the descriptor
- **description**: Optional help text
- **value**: Current value from ConfigDB, falling back to `default` when unset
- **options** (`select` only): `[{"value": ..., "label": ...}]`. Resolved at request time when the descriptor names an `options_url`
- **min**, **max**, **step** (`number` only): Bounds. Always present — an entry without usable bounds is dropped from the response
- **max_length**, **pattern** (`text` only): Optional limits, see below
- **widget**: Optional presentation hint, e.g. `slider` for a `number`

**Notes:**
- `type` is one of `toggle`, `select`, `number`, `secret`, `text`
- A `select` whose options come from `options_url` is fetched while building this
  response. Only loopback URLs are accepted, with a short timeout. If the source
  is unreachable, the currently stored value is returned as the sole option so
  the user's choice is not blanked out
- Settings entries that fail validation are omitted; the rest of the player is
  still returned

#### Setting type: `secret`

For credentials. Declared like any other setting:

```json
{ "key": "api_key", "type": "secret", "label": "Streaming service API key", "default": "" }
```

Stored encrypted in ConfigDB (`secure=True`, Fernet, per-device key at
`/etc/configdb.key`). **There is no read-back path.** The players listing
reports the setting with `"is_set": true|false` and no `value` field, and the
value never appears in a response body or a log line.

Writing an empty or whitespace-only string deletes the stored value — this is
how a "remove credential" action is implemented. Values are stripped before
storage, so a pasted trailing newline does not become part of the credential. A
non-string value is rejected.

#### Setting type: `text`

For free text such as a server address. Declared like any other setting:

```json
{ "key": "server_url", "type": "text", "label": "Server address", "default": "", "pattern": "^(https?://.+)?$" }
```

The value is a string, stripped of leading and trailing whitespace before
storage, and is returned in the players listing as `value` (unlike `secret`).

Two optional limits are enforced on write, and a violation is rejected with a
400 and nothing stored:

- `max_length`: positive integer, default 256. Longer values fail with
  `<key>: too long (max <n>)`
- `pattern`: a regular expression the whole value must match (full match, not a
  substring search). A mismatch fails with `<key>: invalid format`

A non-string value fails with `<key>: must be a string`. An entry whose
`pattern` is not a valid regular expression, or whose `max_length` is not a
positive integer, is omitted from the listing.

### `GET /api/v1/players/icon/<name>`

Serve a player's icon.

**Response:** the SVG document, `Content-Type: image/svg+xml`, cacheable for one
hour.

**Notes:**
- `name` accepts letters, digits, underscore and hyphen only; anything else is
  rejected rather than resolved as a path
- Returns 404 when no matching icon is installed

### `PUT /api/v1/players/<systemd_service>/settings`

Persist setting values for one player. `POST` is accepted as well.

**Request Body:**
```json
{
  "stream": "AU-U22-f0f33b : 1",
  "latency": 10
}
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "applied": ["stream", "latency"],
    "errors": []
  }
}
```

**Error Response (400):**
```json
{
  "status": "error",
  "message": "latency: out of range (3..30)"
}
```

**Notes:**
- Keys not declared by the descriptor are rejected
- `number` values are checked against the declared `min`/`max`; an out-of-range
  or non-numeric value is not stored
- A request that applies nothing and produced errors returns **400**. A request
  that applies some keys returns **200** with the remaining problems listed in
  `errors`, so partial success is visible rather than silent
- Values are stored in ConfigDB under `player.<systemd_service>.<key>`, as text.
  Plugins read them back from there; nothing is pushed to the plugin, so it is
  responsible for noticing changes

## Settings Management

The Settings Management API provides functionality for saving and restoring system settings. Modules can register settings that should persist across system restarts or configuration changes.

**Key Features:**
- Automatic saving of settings when values change
- Manual save/restore operations via API
- Command-line restore during system startup
- Per-module setting registration
- Settings stored in configdb with `saved-setting.` prefix

### `GET /api/v1/settings`

List all registered settings and their current saved values.

**Response (Success):**
```json
{
  "status": "success",
  "data": {
    "registered_settings": [],
    "saved_settings": {},
    "registered_count": 0,
    "saved_count": 0
  }
}
```

**Response Fields:**
- **registered_settings**: Array of setting names that are registered for save/restore
- **saved_settings**: Object mapping saved setting names to their stored values
- **registered_count**: Number of registered settings
- **saved_count**: Number of settings that have saved values

### `POST /api/v1/settings/save`

Save all current settings to configdb for later restoration.

**Response (Success):**
```json
{
  "status": "success",
  "message": "Saved 0/0 settings",
  "data": {
    "results": {},
    "successful": 0,
    "total": 0
  }
}
```

**Response Fields:**
- **results**: Object mapping setting names to success status (true/false)
- **successful**: Number of settings saved successfully
- **total**: Total number of settings attempted

### `POST /api/v1/settings/restore`

Restore all saved settings from configdb.

**Response (Success):**
```json
{
  "status": "success",
  "message": "Restored 0/0 settings",
  "data": {
    "results": {},
    "successful": 0,
    "total": 0
  }
}
```

**Response Fields:**
- **results**: Object mapping setting names to success status (true/false)
- **successful**: Number of settings restored successfully
- **total**: Total number of settings attempted

## Script Management

The script management API allows execution of predefined scripts configured in the server configuration file. This provides a secure way to execute system administration scripts through the API.

#### `GET /api/v1/scripts`

List all configured scripts available for execution.

**Response (200):**
```json
{
  "status": "success",
  "message": "Scripts listed successfully",
  "data": {
    "scripts": [
      {
        "id": "resetsystem",
        "name": "Reset System Configuration",
        "description": "Reset system to base configuration",
        "path": "/usr/sbin/hifiberry-baseconfig",
        "args": ["--force"]
      }
    ],
    "count": 1
  }
}
```

#### `GET /api/v1/scripts/{script_id}`

Get detailed information about a specific script, including availability status.

**Parameters:**
- `script_id` (string): The unique identifier of the script

**Success Response (200):**
```json
{
  "status": "success",
  "message": "Script information retrieved successfully",
  "data": {
    "id": "resetsystem",
    "name": "Reset System Configuration",
    "description": "Reset system to base configuration",
    "path": "/usr/sbin/hifiberry-baseconfig",
    "args": ["--force"],
    "path_exists": true,
    "path_executable": true,
    "ready": true
  }
}
```

**Error Response (404 - Script Not Found):**
```json
{
  "status": "error",
  "message": "Script \"nonexistent\" not found in configuration",
  "error": "script_not_found",
  "data": {
    "script_id": "nonexistent",
    "available_scripts": ["resetsystem"]
  }
}
```

#### `POST /api/v1/scripts/{script_id}/execute`

Execute a configured script. Supports both synchronous and background execution modes.

**Parameters:**
- `script_id` (string): The unique identifier of the script to execute

**Request Body (Optional):**
```json
{
  "background": false,
  "timeout": 300
}
```

**Request Parameters:**
- `background` (boolean, optional): Execute in background mode (default: false)
- `timeout` (number, optional): Timeout in seconds for synchronous execution (default: 300, max: 3600)

**Success Response - Synchronous Execution (200):**
```json
{
  "status": "success",
  "message": "Script \"Reset System Configuration\" executed successfully",
  "data": {
    "script_id": "resetsystem",
    "script_name": "Reset System Configuration",
    "command": "/usr/sbin/hifiberry-baseconfig --force",
    "exit_code": 0,
    "execution_time": 12.34,
    "stdout": "System configuration reset successfully\n",
    "stderr": "",
    "success": true
  }
}
```

**Success Response - Background Execution (200):**
```json
{
  "status": "success",
  "message": "Script \"Reset System Configuration\" started in background",
  "data": {
    "script_id": "resetsystem",
    "script_name": "Reset System Configuration",
    "command": "/usr/sbin/hifiberry-baseconfig --force",
    "execution_mode": "background",
    "note": "Script is running in background. Check system logs for completion status."
  }
}
```

**Error Response (404 - Script Not Found):**
```json
{
  "status": "error",
  "message": "Script \"nonexistent\" not found in configuration",
  "error": "script_not_found",
  "data": {
    "script_id": "nonexistent",
    "available_scripts": ["resetsystem"]
  }
}
```

**Error Response (404 - Script Path Not Found):**
```json
{
  "status": "error",
  "message": "Script path does not exist: /usr/sbin/nonexistent-script",
  "error": "script_path_not_found",
  "data": {
    "script_id": "resetsystem",
    "script_path": "/usr/sbin/nonexistent-script"
  }
}
```

**Error Response (500 - Execution Timeout):**
```json
{
  "status": "error",
  "message": "Script \"Reset System Configuration\" execution timed out",
  "error": "execution_timeout",
  "data": {
    "script_id": "resetsystem",
    "script_name": "Reset System Configuration",
    "timeout": 300
  }
}
```

**Notes:**
- Only scripts explicitly configured in the server configuration file can be executed
- Script paths are validated for existence and execute permissions before execution
- Synchronous execution waits for completion and returns full output
- Background execution starts the script and returns immediately
- Execution timeout applies only to synchronous execution
- Background scripts have a maximum timeout of 1 hour
- All script executions are logged for audit purposes

## Configuration File

The server configuration file `/etc/configserver/configserver.json` controls system behavior and API permissions:

```json
{
  "systemd": {
    "shairport": "all",
    "raat": "all",
    "mpd": "all",
    "squeezelite": "all",
    "librespot": "all"
  },
  "filesystem": {
    "allowed_symlink_destinations": [
      "/var/lib/mpd/music/"
    ]
  },
  "scripts": {
    "resetsystem": {
      "name": "Reset System Configuration",
      "path": "/usr/sbin/hifiberry-baseconfig",
      "args": ["--force"],
      "description": "Reset system to base configuration"
    }
  }
}
```

**Systemd Configuration:**
- `"all"` - Allows all operations: start, stop, restart, enable, disable, status
- `"status"` - Allows only status checking
- No entry - Defaults to "status" only

**Filesystem Configuration:**
- `allowed_symlink_destinations`: Array of directory paths where symlink operations are permitted
- Without this configuration, no filesystem operations are allowed
- Directory paths should end with `/` for clarity

**Script Configuration:**
- Each script requires a unique identifier as the key
- `name`: Human-readable name for the script
- `path`: Full path to the executable script
- `args`: Array of command-line arguments (optional)
- `description`: Description of what the script does (optional)
- Only configured scripts can be executed through the API

The configuration file is managed by the `ConfigParser` class, which provides centralized configuration management for all components.

## Examples

### Configuration Management

**Get version information:**
```bash
curl http://localhost:1081/version
```

**Get system information:**
```bash
curl http://localhost:1081/api/v1/systeminfo
```

**Get all configuration keys:**
```bash
curl http://localhost:1081/api/v1/keys
```

**Get specific configuration value:**
```bash
curl http://localhost:1081/api/v1/key/volume
```

**Set configuration value:**
```bash
curl -X POST -H "Content-Type: application/json" \
     -d '{"value":"75"}' \
     http://localhost:1081/api/v1/key/volume
```

**Set secure/encrypted value:**
```bash
curl -X POST -H "Content-Type: application/json" \
     -d '{"value":"secret","secure":true}' \
     http://localhost:1081/api/v1/key/password
```

**Delete configuration:**
```bash
curl -X DELETE http://localhost:1081/api/v1/key/volume
```

### System Service Management

**List all configured services:**
```bash
curl http://localhost:1081/api/v1/systemd/services
```

**Get service status:**
```bash
curl http://localhost:1081/api/v1/systemd/service/shairport
```

**Check if service exists:**
```bash
curl http://localhost:1081/api/v1/systemd/service/shairport/exists
```

**Start a service:**
```bash
curl -X POST http://localhost:1081/api/v1/systemd/service/shairport/start
```

**Stop a service:**
```bash
curl -X POST http://localhost:1081/api/v1/systemd/service/shairport/stop
```

**Restart a service:**
```bash
curl -X POST http://localhost:1081/api/v1/systemd/service/shairport/restart
```

**Enable a service:**
```bash
curl -X POST http://localhost:1081/api/v1/systemd/service/shairport/enable
```

**Disable a service:**
```bash
curl -X POST http://localhost:1081/api/v1/systemd/service/shairport/disable
```

### SMB/CIFS Management

**Discover SMB servers on the network:**
```bash
curl http://localhost:1081/api/v1/smb/servers
```

**Test connection to a server (using URL path):**
```bash
curl -X POST http://localhost:1081/api/v1/smb/test/192.168.1.100 \
  -H "Content-Type: application/json"
```

**Test connection with server in request body:**
```bash
curl -X POST http://localhost:1081/api/v1/smb/test/placeholder \
  -H "Content-Type: application/json" \
  -d '{"server": "192.168.1.100"}'
```

**Test connection with authentication:**
```bash
curl -X POST http://localhost:1081/api/v1/smb/test/192.168.1.100 \
  -H "Content-Type: application/json" \
  -d '{"username": "musicuser", "password": "mypass"}'
```

**Test connection with server and authentication in body:**
```bash
curl -X POST http://localhost:1081/api/v1/smb/test/placeholder \
  -H "Content-Type: application/json" \
  -d '{"server": "192.168.1.100", "username": "musicuser", "password": "mypass"}'
```

**List shares on a server:**
```bash
curl http://localhost:1081/api/v1/smb/shares/192.168.1.100
```

**List shares with authentication:**
```bash
curl "http://localhost:1081/api/v1/smb/shares/192.168.1.100?username=musicuser&password=mypass"
```

**Get detailed share information:**
```bash
curl "http://localhost:1081/api/v1/smb/shares/192.168.1.100?detailed=true"
```

**List all configured mounts:**
```bash
curl http://localhost:1081/api/v1/smb/mounts
```

**Create a music share configuration:**
```bash
curl -X POST -H "Content-Type: application/json" \
     -d '{
       "action": "add",
       "server": "192.168.1.100",
       "share": "music",
       "mountpoint": "/data/music",
       "user": "musicuser",
       "password": "mypass",
       "version": "SMB3",
       "options": "rw,uid=1000,gid=1000"
     }' \
     http://localhost:1081/api/v1/smb/mount
```

**Create configuration with minimal settings (guest access):**
```bash
curl -X POST -H "Content-Type: application/json" \
     -d '{
       "action": "add",
       "server": "192.168.1.100",
       "share": "public-music"
     }' \
     http://localhost:1081/api/v1/smb/mount
```

**Mount all configured shares via systemd service:**
```bash
curl -X POST http://localhost:1081/api/v1/smb/mount-all
```

**Remove a share configuration:**
```bash
curl -X POST -H "Content-Type: application/json" \
     -d '{
       "action": "remove",
       "server": "192.168.1.100",
       "share": "music"
     }' \
     http://localhost:1081/api/v1/smb/mount
```

### System Management

**Reboot the system immediately:**
```bash
curl -X POST http://localhost:1081/api/v1/system/reboot
```

**Reboot the system with 30 second delay:**
```bash
curl -X POST -H "Content-Type: application/json" \
     -d '{"delay": 30}' \
     http://localhost:1081/api/v1/system/reboot
```

**Shutdown the system immediately:**
```bash
curl -X POST http://localhost:1081/api/v1/system/shutdown
```

**Shutdown the system with 60 second delay:**
```bash
curl -X POST -H "Content-Type: application/json" \
     -d '{"delay": 60}' \
     http://localhost:1081/api/v1/system/shutdown
```

### Network Configuration

**Get network configuration:**
```bash
curl http://localhost:1081/api/v1/network
```

### I2C Device Management

**Scan I2C bus for devices:**
```bash
curl http://localhost:1081/api/v1/i2c/devices
```

**Scan specific I2C bus:**
```bash
curl "http://localhost:1081/api/v1/i2c/devices?bus=0"
```

### Settings Management

**List all registered and saved settings:**
```bash
curl http://localhost:1081/api/v1/settings
```

**Save all current settings:**
```bash
curl -X POST http://localhost:1081/api/v1/settings/save
```

**Restore all saved settings:**
```bash
curl -X POST http://localhost:1081/api/v1/settings/restore
```

### Filesystem Management

**List symlinks in MPD music directory:**
```bash
curl -X POST -H "Content-Type: application/json" \
     -d '{"directory": "/var/lib/mpd/music/"}' \
     http://localhost:1081/api/v1/filesystem/symlinks
```

**List symlinks with error handling:**
```bash
# This will fail if directory is not in allowed destinations
curl -X POST -H "Content-Type: application/json" \
     -d '{"directory": "/unauthorized/path/"}' \
     http://localhost:1081/api/v1/filesystem/symlinks
```

### Filesystem Management

#### `POST /api/v1/filesystem/symlinks`

List all symlinks in a specified directory, including their destinations. The directory must be configured in the server's allowed destinations list.

**Security:** Access is restricted to directories listed in `allowed_symlink_destinations` configuration. Without configuration, no directories are accessible.

**Request Body:**
```json
{
  "directory": "/var/lib/mpd/music/"
}
```

**Parameters:**
- `directory` (string, required): Directory path to scan for symlinks. Must be in allowed destinations list.

**Success Response (200):**
```json
{
  "status": "success",
  "message": "Symlinks listed successfully",
  "data": {
    "directory": "/var/lib/mpd/music/",
    "symlinks": [
      {
        "name": "MyMusic",
        "path": "/var/lib/mpd/music/MyMusic",
        "target": "/data/nas-music/collection",
        "absolute_target": "/data/nas-music/collection",
        "target_exists": true,
        "modified": 1642781234.567,
        "permissions": "755"
      },
      {
        "name": "Archive",
        "path": "/var/lib/mpd/music/Archive",
        "target": "../backup/old-music",
        "absolute_target": "/var/lib/mpd/backup/old-music",
        "target_exists": false,
        "modified": 1642781134.432,
        "permissions": "755"
      }
    ],
    "count": 2
  }
}
```

**Error Response (403 - Directory Not Allowed):**
```json
{
  "status": "error",
  "message": "Directory is not in allowed destinations",
  "error": "directory_not_allowed",
  "data": {
    "directory": "/unauthorized/path/",
    "allowed_destinations": ["/var/lib/mpd/music/"]
  }
}
```

**Error Response (404 - Directory Not Found):**
```json
{
  "status": "error",
  "message": "Directory does not exist",
  "data": {
    "directory": "/nonexistent/path/"
  }
}
```

**Error Response (403 - No Configuration):**
```json
{
  "status": "error",
  "message": "Directory access is not allowed - no destinations configured",
  "error": "directory_access_not_allowed"
}
```

**Response Fields:**
- `name`: Symlink filename
- `path`: Full path to the symlink
- `target`: Raw symlink target (as stored in the symlink)
- `absolute_target`: Resolved absolute path of the target
- `target_exists`: Boolean indicating if the target exists
- `modified`: Unix timestamp of symlink modification time
- `permissions`: Octal permission string
- `error`: Error message if symlink details cannot be accessed

## Configuration File

The server configuration file `/etc/configserver/configserver.json` controls which destinations are allowed for filesystem operations:

```json
{
  "systemd": {
    "shairport": "all",
    "raat": "all",
    "mpd": "all",
    "squeezelite": "all",
    "librespot": "all"
  },
  "filesystem": {
    "allowed_symlink_destinations": [
      "/var/lib/mpd/music/"
    ]
  }
}
```

**Filesystem Configuration:**
- `allowed_symlink_destinations`: Array of directory paths where symlink operations are permitted
- Without this configuration, no filesystem operations are allowed
- Directory paths should end with `/` for clarity

### Script Management

**List all available scripts:**
```bash
curl http://localhost:1081/api/v1/scripts
```

**Get information about a specific script:**
```bash
curl http://localhost:1081/api/v1/scripts/resetsystem
```

**Execute a script synchronously:**
```bash
curl -X POST http://localhost:1081/api/v1/scripts/resetsystem/execute
```

**Execute a script in background:**
```bash
curl -X POST -H "Content-Type: application/json" \
     -d '{"background": true}' \
     http://localhost:1081/api/v1/scripts/resetsystem/execute
```

**Execute a script with custom timeout:**
```bash
curl -X POST -H "Content-Type: application/json" \
     -d '{"timeout": 600}' \
     http://localhost:1081/api/v1/scripts/resetsystem/execute
```

## Volume Management

### `GET /api/v1/volume/headphone/controls`

List available headphone volume controls on the current sound card.

**Response:**
```json
{
  "status": "success",
  "data": {
    "controls": ["Headphone"],
    "count": 1
  }
}
```

**Response (No headphone controls):**
```json
{
  "status": "success",
  "data": {
    "controls": [],
    "count": 0
  }
}
```

### `GET /api/v1/volume/headphone`

Get the current headphone volume.

**Response:**
```json
{
  "status": "success",
  "data": {
    "volume": 75,
    "control": "Headphone"
  }
}
```

**Error Response (No headphone controls):**
```json
{
  "status": "error",
  "message": "No headphone volume controls available on this sound card"
}
```

### `POST /api/v1/volume/headphone`

Set the headphone volume.

**Request Body:**
```json
{
  "volume": 80
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Headphone volume set to 80%",
  "data": {
    "volume": 80
  }
}
```

**Error Responses:**

Missing volume parameter:
```json
{
  "status": "error",
  "message": "volume parameter is required"
}
```

Invalid volume range:
```json
{
  "status": "error",
  "message": "Volume must be between 0 and 100"
}
```

No headphone controls:
```json
{
  "status": "error",
  "message": "No headphone volume controls available on this sound card"
}
```

### `POST /api/v1/volume/headphone/store`

Store the current headphone volume setting.

**Response:**
```json
{
  "status": "success",
  "message": "Headphone volume stored successfully"
}
```

**Error Response:**
```json
{
  "status": "error",
  "message": "No headphone volume controls available on this sound card"
}
```

### `POST /api/v1/volume/headphone/restore`

Restore the previously stored headphone volume setting.

**Response:**
```json
{
  "status": "success",
  "message": "Headphone volume restored successfully"
}
```

**Error Response:**
```json
{
  "status": "error",
  "message": "No headphone volume settings found or no compatible controls available"
}
```

**Notes:**
- Headphone volume controls are only available on sound cards with headphone amplifiers (currently only DAC2 Pro)
- Volume values are specified as percentages (0-100)
- The system automatically detects available headphone controls from a predefined list
- Store/restore operations save settings in the configuration database for persistence across reboots

## Error Responses

| HTTP Code | Description | Example Response |
|-----------|-------------|------------------|
| 400 | Bad Request | `{"status": "error", "message": "Missing required field: value"}` |
| 403 | Forbidden | `{"status": "error", "message": "Operation \"start\" not allowed for service \"restricted-service\". Allowed operations: [\"status\"]"}` |
| 404 | Not Found | `{"status": "error", "message": "Configuration key not found"}` or `{"status": "error", "message": "Service \"nonexistent-service\" does not exist on the system"}` |
| 500 | Internal Server Error | `{"status": "error", "message": "Failed to retrieve configuration data"}` |

## Security Considerations

- The configuration server runs with elevated privileges to manage system services
- Service operations are strictly controlled by the configuration file permissions
- Only services explicitly configured in `/etc/configserver/configserver.json` can be controlled
- Services not listed or marked as "status" only allow status checking
- All systemd operations have a 30-second timeout to prevent hanging requests
- Filesystem operations are restricted to configured allowed destinations
- Script execution is limited to predefined scripts in the configuration file
- Script paths are validated for existence and execute permissions before execution

---

*HiFiBerry Configuration API v2.21.0*
